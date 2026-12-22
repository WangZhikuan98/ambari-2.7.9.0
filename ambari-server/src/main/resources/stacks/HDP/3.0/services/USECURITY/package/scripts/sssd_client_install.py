#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import subprocess
import sys

# 确保能导入同级目录下的模块
sys.path.append(os.path.dirname(__file__))

from resource_management import *
from resource_management.libraries.script.script import Script
from resource_management.core.resources.system import Execute, File
from resource_management.core.resources.service import Service
from resource_management.core.exceptions import ClientComponentHasNoStatus

from log_utils import Logger
from sssd_client import SSSDClient


class SSSDServerInstall(Script):
  def __init__(self):
    super(SSSDServerInstall, self).__init__()
    self.params = None
    self.sssd = None
    # 初始化日志对象
    self.logger = Logger(
      "/tmp/sssd-server-install/sssd-server-install.log",
      "SSSD Client Install"
    )

  def _init_components(self, env):
    # 初始化服务组件
    import params
    env.set_params(params)
    self.params = params
    self.sssd = SSSDClient(self.params)

  def install(self, env):
    self._init_components(env)
    # 准备环境
    self._prepare_environment()
    # 安装 SSSD 软件包（通常包括 sssd, sssd-common, sssd-{ldap,ad,krb5} 等）
    # 这里假设由 Package 资源或上层统一安装，或 SSSDClient 内部处理
    if self.sssd:
      self.sssd.install()
      self.sssd.configure()

  def start(self, env):
    self._init_components(env)
    import params
    env.set_params(params)

  def stop(self, env):
    self._init_components(env)
    import params
    env.set_params(params)

  def status(self, env):
    raise ClientComponentHasNoStatus()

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

    # 创建sssd日志目录
    Execute('rm -f /var/log/sssd/sssd.log')
    Directory('/var/log/sssd', owner='root', group='root', mode=0o755, create_parents=True)

    self.logger.log("LDAP服务环境准备完成。")


if __name__ == "__main__":
  SSSDServerInstall().execute()
