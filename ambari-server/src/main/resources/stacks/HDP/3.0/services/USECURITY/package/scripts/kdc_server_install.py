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
from kdc_server import KdcServer


class KdcServerInstall(Script):
  def __init__(self):
    super(KdcServerInstall, self).__init__()
    self.params = None
    self.kdc = None
    # 初始化日志对象
    self.logger = Logger(
      "/tmp/kdc-server-install/kdc-server-install.log",
      "KDC Server Install"
    )

  def _init_components(self, env):
    # 初始化服务组件
    import params
    env.set_params(params)
    self.params = params
    self.kdc = KdcServer(self.params)

  def install(self, env):
    self._init_components(env)
    # 安装KDC软件包
    self.kdc.install()
    # 准备环境
    self.prepare_environment()
    # 配置KDC
    self.kdc.configure()

  def start(self, env):
    self._init_components(env)
    # 启动KDC服务
    self.kdc.start()

  def stop(self, env):
    self._init_components(env)
    # 停止KDC服务
    if self.kdc:
      self.kdc.stop()

  def status(self, env):
    self._init_components(env)
    # 检查KDC服务状态
    if self.kdc:
      self.kdc.status()

  def prepare_environment(self):
    """准备系统环境：适用于KDC"""
    self.logger.log("开始准备KDC服务环境...")

    # 关闭SELinux
    File('/etc/selinux/config', content='SELINUX=disabled\n', owner='root', group='root')
    Execute('setenforce 0', ignore_failures=True, logoutput=True, tries=2, try_sleep=5)
    self.logger.log("成功配置SELinux为disabled")

    # 停止并禁用防火墙
    Execute('systemctl stop firewalld', ignore_failures=True)
    Execute('systemctl disable firewalld', ignore_failures=True)

    # 创建日志目录
    Execute('rm -f /app/logs/krb5kdc.log')
    Execute('rm -f /app/logs/kadmind.log')
    Directory('/app/logs', owner='root', group='root', mode=0o755, create_parents=True)

    self.logger.log("KDC服务环境准备完成。")


if __name__ == "__main__":
  KdcServerInstall().execute()
