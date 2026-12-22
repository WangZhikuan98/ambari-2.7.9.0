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
from kadmin_server import KAdminServer


class KAdminServerInstall(Script):
  def __init__(self):
    super(KAdminServerInstall, self).__init__()
    self.params = None
    self.kadmin = None
    # 初始化日志对象
    self.logger = Logger(
      "/tmp/kadmin-server-install/kadmin-server-install.log",
      "KAdmin Server Install"
    )

  def _init_components(self, env):
    # 初始化服务组件
    import params
    env.set_params(params)
    self.params = params
    self.kadmin = KAdminServer(self.params)

  def install(self, env):
    self._init_components(env)
    # 安装KDC软件包
    self.kadmin.install()
    # 配置KDC
    self.kadmin.configure()

  def start(self, env):
    self._init_components(env)
    # 启动KDC服务
    self.kadmin.start()

  def stop(self, env):
    self._init_components(env)
    # 停止KDC服务
    if self.kadmin:
      self.kadmin.stop()

  def status(self, env):
    self._init_components(env)
    # 检查KDC服务状态
    if self.kadmin:
      self.kadmin.status()


if __name__ == "__main__":
  KAdminServerInstall().execute()
