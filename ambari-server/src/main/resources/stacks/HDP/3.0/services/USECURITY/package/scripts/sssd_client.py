#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os

from resource_management import *
from log_utils import Logger


class SSSDClient:
  def __init__(self, params):
    self.params = params
    self.logger = Logger(
      "/tmp/ldap-kerberos-ha/sssd-server-install.log",
      "SSSD Client"
    )

  def install(self):
    """安装SSSD及相关依赖软件包"""
    if self.params.os_type == 'kylin':
      # 麒麟系统
      Package(['sssd'])
      # 可选：卸载冲突的旧版本或非标准包（如有）
      Execute('rpm -e sssd-tools --nodeps', ignore_failures=True)

    elif self.params.os_type == 'redflag' and self.params.arch == 'aarch64':
      # 红旗系统 ARM 架构
      Package(['sssd'])

    elif self.params.os_type == 'redflag' and self.params.arch == 'x86_64':
      # 红旗系统 x86_64 架构
      Package(['sssd'])
    elif self.params.os_type == 'centos':
      # CentOS / RHEL 系统
      Package(['sssd'])
    else:
      raise ValueError("根据系统类型安装SSSD软件包时，未知系统类型！" + self.params.os_type)

    # 安装前先停止 SSSD 服务
    Execute('systemctl stop sssd', ignore_failures=True)

    # 通常配置文件是 /etc/sssd/sssd.conf
    _sssd_conf_file = self.params.sssd_conf_file
    self.logger.log("Configuring sssd.conf: %s" % _sssd_conf_file)
    Execute("rm -f %s" % _sssd_conf_file)

    # 添加额外的配置逻辑，如设置权限、生成配置等
    __sssd_conf_content = """[sssd]
services = nss
domains = bdp

[pam]

[domain/bdp]
id_provider = ldap
access_provider = ldap
ldap_access_order = filter
ldap_access_filter = (objectClass=posixAccount)
ldap_uri = ldaps://%(ldap_uri)s:636
ldap_search_base = %(ldap_search_base)s
ldap_tls_cacert = %(ldap_tls_cacert)s
ldap_default_bind_dn = %(ldap_default_bind_dn)s
ldap_default_authtok = %(ldap_default_authtok)s
ldap_tls_reqcert = never
""" % {
      'ldap_uri': self.params.ldap_master_node1_ip,
      'ldap_search_base': self.params.ldap_search_base,
      'ldap_tls_cacert': self.params.tls_ca_crt_file,
      'ldap_default_bind_dn': self.params.ldap_default_bind_dn,
      'ldap_default_authtok': self.params.ldap_default_authtok,
    }
    File(_sssd_conf_file, content=__sssd_conf_content, owner='root', group='root', mode=0600)

    self.logger.log("SSSD install successfully")

  def configure(self):
    Execute('systemctl start sssd')
    Execute('systemctl enable sssd')
    self.logger.log("SSSD configured (start & enable) successfully")


def _check_process_status(pid_file):
  try:
    with open(pid_file, 'r') as f:
      pid = int(f.read().strip())
    os.kill(pid, 0)  # 检查进程是否存在
  except (IOError, ValueError, OSError):
    raise ComponentIsNotRunning("SSSD is not running. PID file: %s" % pid_file)
