#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os

from resource_management import *
from log_utils import Logger


class KAdminServer:
  def __init__(self, params):
    self.params = params
    self.logger = Logger(
      "/tmp/ldap-kerberos-ha/kadmin-server-install.log",
      "KAdmin Server"
    )

  def install(self):
    self.logger.log("Installing Kadmin Server (kadmind) ...")
    # 如果有单独的包需要安装，可以在此添加，比如某些平台的 kadmin 工具包
    # 一般 kadmind 已包含在 krb5-server 中，通常无需额外操作
    self.logger.log("Kadmin Server installed (usually part of krb5-server).")

  def configure(self):
    self.logger.log("Configuring Kadmin Server...")
    # 如果有 kadmin 特有的配置，可以在这里处理
    # 比如额外的 acl、权限、端口等
    self.logger.log("Kadmin Server configured.")

  def start(self):
    self.logger.log("Starting Kadmin (kadmind) service...")
    Execute('systemctl start kadmin')
    Execute('systemctl enable kadmin')
    self.logger.log("Kadmin (kadmind) service started.")

    # KDC服务 kadmin 日志优化及日志文件切割
    __kadmin_logfile_path = "/app/logs/kadmind.log"
    self.logger.log("Configuration KDC chmod %s ..." % __kadmin_logfile_path)
    Execute('chmod 775 ' + __kadmin_logfile_path, ignore_failures=True)
    Execute('chown ambari:ambari ' + __kadmin_logfile_path, ignore_failures=True)
    self.logger.log("Configuration KDC chmod %s successfully" % __kadmin_logfile_path)
    self.logger.log("Configuration KDC logrotate.d/kadmind...")
    _ldap_logrotated_context = _config_logrotated_kadmin(__kadmin_logfile_path)
    Execute('rm -rf /etc/logrotate.d/kadmind')
    File('/etc/logrotate.d/kadmind', content=_ldap_logrotated_context, owner='root', group='root')
    self.logger.log("Configuration KDC logrotate.d/kadmind successfully")

  def stop(self):
    self.logger.log("Stopping Kadmin (kadmind) service...")
    Execute('systemctl stop kadmin')
    self.logger.log("Kadmin (kadmind) service stopped.")

  def status(self):
    _check_process_status('/var/run/kadmind.pid')


def _config_logrotated_kadmin(__kadmin_logfile_path):
  return """%(kadmin_logfile_path)s {
su root hadoop 
    missingok 
    monthly 
    rotate 12 
    compress 
    notifempty 
    create 0775 ambari ambari 
    postrotate 
        /bin/kill -HUP `cat /var/run/kadmind.pid 2>/dev/null` 2> /dev/null || true 
    endscript 
} 
""" % {
    'kadmin_logfile_path': __kadmin_logfile_path
  }


def _check_process_status(pid_file):
  try:
    with open(pid_file, 'r') as f:
      pid = int(f.read().strip())
    os.kill(pid, 0)  # 检查进程是否存在
  except (IOError, ValueError, OSError):
    raise ComponentIsNotRunning("Kadmin (kadmind) is not running. PID file: %s" % pid_file)
