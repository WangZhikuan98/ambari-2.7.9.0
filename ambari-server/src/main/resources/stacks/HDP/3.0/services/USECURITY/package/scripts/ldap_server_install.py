#!/usr/bin/env python
# -*- coding: utf-8 -*-

import sys
import os

# 确保能导入同级目录下的模块
sys.path.append(os.path.dirname(__file__))

from resource_management import *
from resource_management.libraries.script.script import Script
from resource_management.core.resources.system import Execute, File
from resource_management.core.resources.service import Service

from log_utils import Logger
from ldap_server import LdapServer


class LdapServerInstall(Script):
  def __init__(self):
    super(LdapServerInstall, self).__init__()
    self.params = None
    self.ldap = None
    # 初始化日志对象
    self.logger = Logger(
      "/tmp/ldap-server-install/ldap-server-install.log",
      "LDAP Server Install"
    )

  def _init_components(self, env):
    # 初始化服务组件
    import params
    env.set_params(params)
    self.params = params
    self.ldap = LdapServer(self.params)

  def install(self, env):
    self._init_components(env)
    # 准备环境
    self._prepare_environment()
    # 安装LDAP软件包
    self.ldap.install()
    # 配置LDAP
    self.ldap.configure()

  def start(self, env):
    self._init_components(env)
    # 启动LDAP服务'
    if self.ldap:
      self.ldap.start()

  def stop(self, env):
    self._init_components(env)
    # 停止LDAP服务
    if self.ldap:
      self.ldap.stop()

  def status(self, env):
    self._init_components(env)
    # 检查LDAP服务状态
    if self.ldap:
      self.ldap.status()

  def _prepare_environment(self):
    """准备系统环境：适用于LDAP"""
    self.logger.log("开始准备LDAP服务环境...")

    # 关闭SELinux
    File('/etc/selinux/config', content='SELINUX=disabled\n', owner='root', group='root')
    Execute('setenforce 0', ignore_failures=True, logoutput=True, tries=2, try_sleep=5)
    self.logger.log("成功配置SELinux为disabled")

    # 停止并禁用防火墙
    Execute('systemctl stop firewalld', ignore_failures=True)
    Execute('systemctl disable firewalld', ignore_failures=True)

    # 创建日志目录
    Execute('rm -f /app/logs/ldap.log')
    Directory('/app/logs', owner='root', group='root', mode=0o755, create_parents=True)

    # 创建LDAP数据目录
    Directory('/app/ldap', owner='root', group='root', mode=0o755, create_parents=True)

    self.logger.log("LDAP服务环境准备完成。")

  def distribute_certificate(self, env):
    import params
    try:
      __tls_cacert_dir = params.tls_cacert_dir
      __ca_crt_file = '%s/ca.crt' % __tls_cacert_dir
      __target_dir = '/etc/openldap/certs/'

      # 遍历所有SSSD Client节点分发证书
      for node in params.sssd_client_nodes:
        if node != params.current_host:  # 跳过当前节点

          # 确保目标目录存在
          Execute('ssh -o StrictHostKeyChecking=no root@%s "mkdir -p %s"' % (node, __target_dir))

          # 使用scp分发证书到其他节点
          cmd = 'scp -o StrictHostKeyChecking=no %s root@%s:%s' % (__ca_crt_file, node, __target_dir)
          Execute(cmd)

          # 在远程节点设置权限
          Execute('ssh -o StrictHostKeyChecking=no root@%s "chmod 755 %sca.crt"' % (node, __target_dir))
          #重启sssd   
          Execute('ssh -o StrictHostKeyChecking=no root@%s "systemctl restart sssd"' % (node))
      self.logger.log("Successfully distributed ca.crt to all SSSD Client nodes")

    except Exception as e:
      raise Exception("Failed to distribute ca.crt to SSSD Client nodes: %s" % str(e))  


if __name__ == "__main__":
  LdapServerInstall().execute()
