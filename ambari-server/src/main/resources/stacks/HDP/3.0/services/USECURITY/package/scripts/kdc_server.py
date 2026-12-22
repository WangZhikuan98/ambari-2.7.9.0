#!/usr/bin/env python
# -*- coding: utf-8 -*-
import os
import subprocess

from resource_management import *

from log_utils import Logger


class KdcServer:
  def __init__(self, params):
    # 使用全局参数对象
    self.params = params

    # 初始化日志对象
    self.logger = Logger(
      "/tmp/ldap-kerberos-ha/kerberos-ha-install.log",
      "KDC Server"
    )

  def install(self):
    """安装Kerberos软件包"""
    self.logger.log("Installing KDC server...")
    if self.params.os_type == 'kylin':
      Package(['krb5-server', 'krb5-workstation'])
    elif self.params.os_type == 'centos':
      Package(['krb5-server', 'krb5-workstation'])
    elif self.params.os_type == 'redflag' and self.params.arch == 'aarch64':
      # 已在LDAP安装中处理
      pass
    elif self.params.os_type == 'redflag' and self.params.arch == 'x86_64':
      # 已在LDAP安装中处理
      pass
    else:
      Package(['krb5-server', 'krb5-workstation'])

    self.logger.log("Installing KDC os_type is " + self.params.os_type + " ,arch is " + self.params.arch)

  def configure(self):
    """配置Kerberos主备"""

    # 创建krb5.conf
    self.logger.log("Configuration KDC krb5.conf...")
    krb5_conf = self._create_krb5_config()
    File('/etc/krb5.conf', content=krb5_conf, owner='root', group='root')
    self.logger.log("Configuration KDC krb5.conf successfully")

    # 创建kdc.conf
    self.logger.log("Configuration KDC kdc.conf...")
    kdc_conf = self._create_kdc_config()
    File('/var/kerberos/krb5kdc/kdc.conf', content=kdc_conf, owner='root', group='root')
    self.logger.log("Configuration KDC kdc.conf successfully")

    # 创建kadm5.acl
    self.logger.log("Configuration KDC kadm5.acl...")
    acl_content = "*/admin@%s *\n" % self.params.realm.upper()
    File('/var/kerberos/krb5kdc/kadm5.acl', content=acl_content, owner='root', group='root')
    self.logger.log("Configuration KDC kadm5.acl successfully")

    # 生成服务密码文件
    self.logger.log("Configuration KDC kdb5_ldap_util create service password_file...")
    self._create_service_password_file()
    self.logger.log("Configuration KDC kdb5_ldap_util create service password_file successfully")

    # 如果是主节点1，创建Kerberos数据库
    if self.params.kdc_node_is_master1:
      self.logger.log("Configuration KDC kdb5_ldap_util create kerberos_db...")
      self._create_kerberos_db()
      self.logger.log("Configuration KDC kdb5_ldap_util create kerberos_db successfully")

  def start(self):
    """启动Kerberos服务"""
    Execute('systemctl start krb5kdc')
    Execute('systemctl enable krb5kdc')

    # KDC服务 krb5kdc 日志优化及日志文件切割
    __kdc_logfile_path = "/app/logs/krb5kdc.log"
    self.logger.log("Configuration KDC chmod %s ..." % __kdc_logfile_path)
    Execute('chmod 775 ' + __kdc_logfile_path, ignore_failures=True)
    Execute('chown ambari:ambari ' + __kdc_logfile_path, ignore_failures=True)
    self.logger.log("Configuration KDC chmod %s successfully" % __kdc_logfile_path)
    self.logger.log("Configuration KDC logrotate.d/krb5kdc...")
    _ldap_logrotated_context = config_logrotated_kdc(__kdc_logfile_path)
    Execute('rm -rf /etc/logrotate.d/krb5kdc')
    File('/etc/logrotate.d/krb5kdc', content=_ldap_logrotated_context, owner='root', group='root')
    self.logger.log("Configuration KDC logrotate.d/krb5kdc successfully")

    # 如果是kylin系统, 判断 sssd-kcm 服务状态是否正常,不正常则重启
    if self.params.os_type == 'kylin':
      self.logger.log("Checking sssd-kcm service status on Kylin system...")
      try:
        # 使用 systemctl 检查 sssd-kcm 服务状态
        Execute('systemctl is-active --quiet sssd-kcm')
        self.logger.log("sssd-kcm service is running normally.")
      except Fail:
        self.logger.log("sssd-kcm service is not running. Restarting...")
        Execute('systemctl restart sssd-kcm', ignore_failures=True)
        Execute('systemctl enable sssd-kcm', ignore_failures=True)
        self.logger.log("sssd-kcm service restarted and enabled.")

    # 添加 admin 用户
    self.logger.log("Configuration KDC kadmin.local add admin...")
    Execute('kadmin.local -q "addprinc -pw %s admin/admin"' % self.params.admin_pwd)
    self.logger.log("Configuration KDC kadmin.local add admin successfully")

  def stop(self):
    """停止Kerberos服务"""
    Execute('systemctl stop krb5kdc')

  def status(self):
    """检查Kerberos服务状态"""
    check_process_status('/var/run/krb5kdc.pid')
    check_process_status('/var/run/kadmind.pid')

  def _create_krb5_config(self):
    """创建Kerberos配置文件"""
    context_info = ""
    if self.params.os_type == 'redflag':
      context_info = "includedir /etc/krb5.conf.d/\n\n"

    # ========== 动态生成 domain_realm 映射 ==========
    self.logger.log("namenode_nodes: " + str(self.params.namenode_nodes))
    self.logger.log("hive_server2_nodes: " + str(self.params.hive_server2_nodes))
    domain_realm_hosts = []
    # 将 namenode_nodes 和 hive_server2_nodes 列表中的节点动态添加到 domain_realm_hosts 中
    if self.params.namenode_nodes:
      domain_realm_hosts.extend(self.params.namenode_nodes)
    if self.params.hive_server2_nodes:
      domain_realm_hosts.extend(self.params.hive_server2_nodes)
    # 可选：过滤掉 None 或空字符串
    domain_realm_hosts = [h for h in domain_realm_hosts if h]

    domain_realm_mappings = []
    for host in domain_realm_hosts:
      domain_realm_mappings.append("  %s = %s" % (host, self.params.realm.upper()))

    # 直接在字符串中嵌入循环生成的行
    domain_realm_mappings_str = '\n'.join(
      "  %s = %s" % (host, self.params.realm.upper())
      for host in domain_realm_hosts if host
    )

    return """
%(context_info)s
[libdefaults]
  debug = false 
  default_realm = %(default_realm)s
  dns_lookup_realm = false
  dns_lookup_kdc = false
  ticket_lifetime = 24h
  renew_lifetime = 90d
  ccache_type = 4
  default_ccache_name = /tmp/krb5cc_%(uid)s
  udp_preference_limit = 1 
  forwardable = true

[realms]
  %(default_realm)s = {
    kdc = %(kdc_master_node1_ip)s
    kdc = %(kdc_master_node2_ip)s
    admin_server = %(kdc_master_node1_ip)s
    default_domain = %(domain)s
    database_module = openldap_ldapconf
    max_life = 1d 0h 0m 0s
    key_stash_file = /var/kerberos/krb5kdc/.k5.%(default_realm)s
    max_renewable_life = 90d 0h 0m 0s 
    dict_file = /usr/share/dict/words
  }

[domain_realm]
  .%(domain)s = %(default_realm)s
  %(domain)s = %(default_realm)s
%(host_mappings)s

[logging]
  default = SYSLOG
  admin_server = FILE:/app/logs/kadmind.log
  kdc = FILE:/app/logs/krb5kdc.log

[dbdefaults]
  ldap_kerberos_container_dn = cn=kerberos,%(base_dn)s

[dbmodules]
  openldap_ldapconf = {
      db_library = kldap
      ldap_servers = ldap://%(kdc_master_node1_ip)s ldap://%(kdc_master_node2_ip)s
      ldap_kerberos_container_dn = cn=kerberos,%(base_dn)s
      ldap_kdc_dn = cn=root,%(base_dn)s
      ldap_kadmind_dn = cn=root,%(base_dn)s
      ldap_service_password_file = /etc/krb5.ldap
      ldap_conns_per_server = 5
  }
""" % {
      'context_info': context_info,
      'default_realm': self.params.realm.upper(),
      'domain': self.params.domain,
      'base_dn': self.params.base_dn,
      'kdc_master_node1_ip': self.params.kdc_master_node1_ip,
      'kdc_master_node2_ip': self.params.kdc_master_node2_ip,
      'uid': "%{uid}",
      'host_mappings': domain_realm_mappings_str  # 动态生成的域名映射行
    }

  def _create_kdc_config(self):
    """创建KDC配置文件"""
    _enctypes = "aes256-cts:normal aes128-cts:normal des3-hmac-sha1:normal arcfour-hmac:normal camellia256-cts:normal camellia128-cts:normal des-hmac-sha1:normal des-cbc-md5:normal des-cbc-crc:normal"

    KDC_CONF_KYLIN = """
[kdcdefaults]
  kdc_ports = 88
  kdc_tcp_ports = 88

[realms]
%(default_realm)s = {
    master_key_type = aes256-cts
    acl_file = /var/kerberos/krb5kdc/kadm5.acl
    dict_file = /usr/share/dict/words
    admin_keytab = /var/kerberos/krb5kdc/kadm5.keytab
    permitted_enctypes = %(_enctypes)s
""" % {
      'default_realm': self.params.realm.upper(),
      '_enctypes': _enctypes
    }

    KDC_CONF_REDFLAG = """
[kdcdefaults]
  kdc_ports = 88
  kdc_tcp_ports = 88

[realms]
%(default_realm)s = {
    master_key_type = aes256-cts
    acl_file = /var/kerberos/krb5kdc/kadm5.acl
    dict_file = /usr/share/dict/words
    admin_keytab = /var/kerberos/krb5kdc/kadm5.keytab
    supported_enctypes = %(_enctypes)s
}
""" % {
      'default_realm': self.params.realm.upper(),
      '_enctypes': _enctypes
    }

    if self.params.os_type == 'kylin' or self.params.os_type == 'centos':

      self.logger.log("检测为麒麟系统，正在生成 kdc.conf（使用 permitted_enctypes）...")
      content = KDC_CONF_KYLIN
      # 修改/usr/share/crypto-policies/DEFAULT/krb5.txt，将 _enctypes 中 内容 加入到 krb5.txt 中 permitted_enctypes 值中
      krb5_policy_file = "/usr/share/crypto-policies/DEFAULT/krb5.txt"
      if os.path.exists(krb5_policy_file):
        self.logger.log("修改 krb5.txt...")
        # 读取原始文件内容
        with open(krb5_policy_file, 'r') as f:
          lines = f.readlines()

        # 查找并更新 permitted_enctypes 行
        updated_lines = []
        found = False
        for line in lines:
          if line.startswith('permitted_enctypes ='):
            existing_enctypes = line.split('=', 1)[1].strip()
            # 合并去重
            combined_enctypes = list(set(existing_enctypes.split()) | set(_enctypes.split()))
            new_line = 'permitted_enctypes = ' + ' '.join(combined_enctypes) + '\n'
            updated_lines.append(new_line)
            found = True
          else:
            updated_lines.append(line)

        # 如果没有找到 permitted_enctypes，则添加
        if not found:
          updated_lines.append('permitted_enctypes = %s\n' % _enctypes)

        # 写回文件
        with open(krb5_policy_file, 'w') as f:
          f.writelines(updated_lines)
        self.logger.log("修改 krb5.txt 完成")

      self.logger.log("检测为麒麟系统，生成 kdc.conf（使用 permitted_enctypes）成功！")
    elif self.params.os_type == 'redflag':
      self.logger.log("检测为红旗系统，正在生成 kdc.conf（使用 supported_enctypes）...")
      content = KDC_CONF_REDFLAG
      self.logger.log("检测为红旗系统，生成 kdc.conf（使用 supported_enctypes）成功！")
    else:
      raise ValueError("根据系统类型初始化KDC配置文件时，未知系统类型！" + self.params.os_type)

    return content

  def _create_service_password_file(self):
    """
    创建服务密码文件，通过 subprocess 模块自动化输入密码
    """
    # 构造 kdb5_ldap_util 命令
    command = [
      'kdb5_ldap_util',
      '-D',
      'uid=ldapadmin,ou=People,%s' % self.params.base_dn,
      '-w',
      self.params.admin_password,
      'stashsrvpw',
      '-f',
      '/etc/krb5.ldap',
      'cn=root,%s' % self.params.base_dn
    ]
    # 打印创建kdc服务密码文件执行命令
    self.logger.log("Exec kdb5_ldap_util create stashsrvpw CMD: %(cmd_str)s" % {'cmd_str': " ".join(command)})

    # 启动子进程
    process = subprocess.Popen(
      command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True
    )

    # 自动输入密码
    stdout, stderr = process.communicate(input="%s\n%s\n" % (self.params.admin_password, self.params.admin_password))

    # 检查执行结果
    if process.returncode != 0:
      self.logger.log("ERROR: Command failed with return code %d" % process.returncode)
      self.logger.log("stdout: " + stdout)
      self.logger.log("stderr: " + stderr)
      raise Exception("Configuration KDC kdb5_ldap_util create service password_file failed")

  def _create_kerberos_db(self):
    """
    创建Kerberos数据库
      1.创建前先检查db是否存在，存在则执行删除
      2.删除成功后再重新创建db
    """
    # 创建前先检查db是否存在，存在则执行删除
    check_command = [
      'kdb5_ldap_util',
      '-D', 'uid=ldapadmin,ou=People,%s' % self.params.base_dn,
      '-w', self.params.admin_password,
      'list'
    ]
    self.logger.log("Checking if Kerberos database exists: %(cmd_str)s" % {'cmd_str': " ".join(check_command)})
    process = subprocess.Popen(
      check_command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True
    )
    stdout, stderr = process.communicate()

    if process.returncode == 0 and self.params.realm.upper() in stdout:
      self.logger.log("Kerberos database already exists. Deleting it first.")
      delete_command = [
        'kdb5_ldap_util',
        '-D', 'uid=ldapadmin,ou=People,%s' % self.params.base_dn,
        '-w', self.params.admin_password,
        'destroy',
        '-r', self.params.realm.upper(),
        '-f'
      ]
      self.logger.log("Exec kdb5_ldap_util delete kerberos db CMD: %(cmd_str)s" % {'cmd_str': " ".join(delete_command)})
      process = subprocess.Popen(
        delete_command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True
      )
      stdout, stderr = process.communicate()
      if process.returncode != 0:
        self.logger.log("命令执行错误: Command failed with return code %d" % process.returncode)
        self.logger.log("删除 Kerberos 数据库 stdout: " + stdout)
        self.logger.log("删除 Kerberos 数据库 stderr: " + stderr)
        raise Exception("配置 KDC kdb5_ldap_util 删除 kerberos db 失败！")

    # 创建Kerberos数据库
    command = [
      'kdb5_ldap_util',
      '-D', 'uid=ldapadmin,ou=People,%s' % self.params.base_dn,
      '-w', self.params.admin_password,
      'create',
      '-r', self.params.realm.upper(),
      '-s'
    ]
    self.logger.log("Exec kdb5_ldap_util create kerberos db CMD: %(cmd_str)s" % {'cmd_str': " ".join(command)})

    # 启动子进程
    process = subprocess.Popen(
      command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True
    )
    # 自动输入密码
    stdout, stderr = process.communicate(input="%s\n%s\n" % (self.params.kdc_master_key, self.params.kdc_master_key))

    # 检查执行结果
    if process.returncode != 0:
      self.logger.log("命令执行错误: Command failed with return code %d" % process.returncode)
      self.logger.log("创建 Kerberos 数据库 stdout: " + stdout)
      self.logger.log("创建 Kerberos 数据库 stderr: " + stderr)
      raise Exception("配置 KDC kdb5_ldap_util 创建 kerberos db 失败！")

    # 同步 .k5.*.COM 文件
    k5_file_path = '/var/kerberos/krb5kdc/.k5.%s' % self.params.realm.upper()
    if os.path.exists(k5_file_path):

      provider_ip = self.params.kdc_master_nodes[1] if self.params.kdc_node_is_master1 else self.params.kdc_master_nodes[0]
      command = [
        'scp',
        '-o', 'StrictHostKeyChecking=no',
        '-o', 'UserKnownHostsFile=/dev/null',
        '-rp',
        '/var/kerberos/krb5kdc/.k5.%s' % self.params.realm.upper(),
        'root@%(provider_ip)s:/var/kerberos/krb5kdc/' % {'provider_ip': provider_ip},
      ]
      self.logger.log("Exec sync .k5.*.COM CMD: %(cmd_str)s" % {'cmd_str': " ".join(command)})

      # 启动子进程
      process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True
      )

      # 等待命令执行完成，不再需要交互输入密码（假设已配置SSH免密）
      stdout, stderr = process.communicate()

      # 检查执行结果
      if process.returncode != 0:
        self.logger.log("命令执行错误: Command failed with return code %d" % process.returncode)
        self.logger.log("同步 .k5.*.COM 文件 stdout: " + stdout)
        self.logger.log("同步 .k5.*.COM 文件 stderr: " + stderr)
        raise Exception("配置 KDC 同步 .k5.*.COM 文件文件失败！")
    else:
      self.logger.log("ERROR: File %s does not exist, skipping .k5.*.COM sync operation!" % k5_file_path)
      raise Exception("同步 .k5.*.COM 文件失败！文件不存在！" + k5_file_path)


def config_logrotated_kdc(__kdc_logfile_path):
  return """%(kdc_logfile_path)s{ 
su root hadoop 
    missingok 
    daily 
    rotate 7 
    compress 
    notifempty 
    create 0775 ambari ambari 
    postrotate 
        /bin/kill -HUP `cat /var/run/krb5kdc.pid 2>/dev/null` 2 >/dev/null || true 
    endscript 
}
""" % {
    'kdc_logfile_path': __kdc_logfile_path
  }


def check_process_status(pid_file):
  """检查进程状态"""
  try:
    with open(pid_file, 'r') as f:
      pid = int(f.read().strip())
    os.kill(pid, 0)
  except (IOError, ValueError, OSError):
    raise ComponentIsNotRunning()
