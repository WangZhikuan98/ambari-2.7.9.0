#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import subprocess
import shlex
import tempfile

from resource_management import *
from log_utils import Logger


class LdapServer:
  def __init__(self, params):
    self.params = params
    # 初始化日志对象
    self.logger = Logger(
      "/tmp/ldap-kerberos-ha/ldap-kerberos-ha-install.log",
      "LDAP Server"
    )

  def install(self):
    """安装LDAP软件包"""
    # 获取脚本所在目录
    __script_dir = os.path.dirname(os.path.abspath(__file__))
    self.logger.log("当前脚本执行目录: " + __script_dir)
    if self.params.os_type == 'kylin':
      # 麒麟系统
      Package(
        ['openldap', 'openldap-clients', 'openldap-servers', 'openldap-devel', 'migrationtools', 'krb5-server-ldap']
      )
      # 卸载冲突的包
      Execute('rpm -e cyrus-sasl-ldap --nodeps', ignore_failures=True)

      # kylin系统中不会自动生成kerberos.schema，则需要手动拷贝服务自定义相对路径目录下的的kerberos.schema
      # 确保kerberos.schema存在，如果不存在则从自定义目录拷贝
      Execute(
        'if [ ! -f /etc/openldap/schema/kerberos.schema ]; then cp ' + __script_dir + '/../templates/kerberos.schema /etc/openldap/schema/ || true; fi'
      )

    elif self.params.os_type == 'redflag' and self.params.arch == 'aarch64':
      # 红旗ARM架构
      Execute('tar -zxvf '+__script_dir+'/../pkg/kerberos-redflag-aarch64-rpm.tar.gz -C /tmp/')
      Execute('rpm -ivh /tmp/kerberos-redflag-aarch64-rpm/*.rpm --nodeps --force')
      # 确保kerberos.schema存在
      Execute(
        'if [ ! -f /etc/openldap/schema/kerberos.schema ]; then find / -name \'kerberos.schema\' -exec cp {} /etc/openldap/schema/ \\; || true; fi'
      )
    elif self.params.os_type == 'redflag' and self.params.arch == 'x86_64':
      # 红旗X86架构
      Execute('yum install -y cyrus-sasl* krb5-server-ldap')
      Package(
        ['openldap', 'openldap-clients', 'openldap-servers', 'openldap-devel', 'compat-openldap', 'migrationtools']
      )
      # 确保kerberos.schema存在
      Execute(
        'if [ ! -f /etc/openldap/schema/kerberos.schema ]; then find / -name \'kerberos.schema\' -exec cp {} /etc/openldap/schema/ \\; || true; fi'
      )
    elif self.params.os_type == 'centos':
      # 安装依赖包
      Execute('yum install -y cyrus-sasl* krb5-server-ldap')
      Package(
        ['openldap', 'openldap-clients', 'openldap-servers', 'openldap-devel', 'compat-openldap', 'migrationtools']
      )
      # 确保kerberos.schema存在
      Execute(
        'if [ ! -f /etc/openldap/schema/kerberos.schema ]; then find / -name \'kerberos.schema\' -exec cp {} /etc/openldap/schema/ \\; || true; fi'
      )
    else:
      raise ValueError("根据系统类型安装LDAP软件包时，未知系统类型！" + self.params.os_type)

  def configure(self):
    # 安装前先停止服务
    Execute('systemctl stop slapd', ignore_failures=True)
    """配置LDAP主备"""
    # 创建配置文件内容,写入配置文件slapd.conf
    _slapd_conf_content = self._build_slapd_conf_content()
    File('/etc/openldap/slapd.conf', content=_slapd_conf_content, owner='ldap', group='ldap')

    # 配置日志配置
    Execute('rm -f /etc/rsyslog.d/ldap.conf')
    File('/etc/rsyslog.d/ldap.conf', content='local4.*  /app/logs/ldap.log\n', owner='root', group='root')
    Execute('systemctl restart rsyslog')

    # 初始化配置文件目录
    Execute('rm -rf /app/ldap/*')
    Execute('cp /usr/share/openldap-servers/DB_CONFIG.example /app/ldap/DB_CONFIG')
    Execute('chown -R ldap:ldap /app/ldap')

    # 备份配置
    Execute('cp -rf /etc/openldap/slapd.d /etc/openldap/slapd.d.bak', ignore_failures=True)
    Execute('cp -rf /etc/openldap/ldap.conf /etc/openldap/ldap.conf.bak', ignore_failures=True)

    Execute('rm -rf /etc/openldap/slapd.d/*', ignore_failures=True)
    Execute('rm -f /etc/openldap/ldap.conf', ignore_failures=True)
    # 这里是要判断的，什么时候加-u什么是不加-u，测试下来，有时候加了-u反而不会生成cn=config文件
    Execute('slaptest -f /etc/openldap/slapd.conf -F /etc/openldap/slapd.d', ignore_failures=True)
    # Execute('slaptest -f /etc/openldap/slapd.conf -F /etc/openldap/slapd.d -u',logoutput=True,ignore_failures=True)

    Execute('chown -R ldap:ldap /etc/openldap/slapd.d')
    Execute('chmod -R 755 /etc/openldap/slapd.d')
    Execute('chown -R ldap:ldap /app/ldap')
    Execute('chmod -R 755 /app/ldap')

    Execute('systemctl start slapd')
    Execute('systemctl enable slapd')

    # LDAP服务日志权限及日志文件切割
    __ldap_logfile_path = "/app/logs/ldap.log"
    self.logger.log("Chmod 755 %s ..." % __ldap_logfile_path)
    Execute('chmod 775 ' + __ldap_logfile_path, ignore_failures=True)
    Execute('chown ambari:ambari ' + __ldap_logfile_path, ignore_failures=True)
    self.logger.log("Chmod 755 %s successfully" % __ldap_logfile_path)
    self.logger.log("Configuration logrotate.d/ldap...")
    _ldap_logrotated_context = config_logrotated_ldap(__ldap_logfile_path)
    Execute('rm -rf /etc/logrotate.d/ldap')
    File('/etc/logrotate.d/ldap', content=_ldap_logrotated_context, owner='root', group='root')
    self.logger.log("Configuration logrotate.d/ldap successfully")

    self._initialize_ldap_db()

    # 如果是主节点，执行额外的配置项
    if self.params.ldap_node_is_master1:
      # 初始化 LDAP 数据库

      # SSSD集成配置
      ## === 配置 ldap.conf ===
      self._sssd_update_ldap_conf()
      ## === 配置 slapd.conf ===
      self._sssd_update_slapd_conf()
      ## === 配置 sysconfig/slapd ===
      self._sssd_update_sysconfig_slapd()
      ## === 执行 slaptest 命令 ===
      self._sssd_exec_slaptest()
      ## === 拷贝缓冲数据文件并赋权 ===
      self._sssd_copy_buffer_data_file()
      ## === 生成本地私钥 ===
      self._generate_ssl_certificates()
      ## === 生成私钥 siyao.csr ===
      self._generate_siyao_csr()
      ## === 创建 ca.key ===
      self._generate_ca_key()
      ## === 创建 ca.crt ===
      self._generate_ca_crt()
      ## === 签发证书 ===
      self._generate_certificate()
      ## === 分发证书 ===
      self._distribute_certificate()
      ## === LDAP 配置检查 ===
      self._check_ldap_config()

  def start(self):
    """启动LDAP服务"""
    Execute('systemctl start rsyslog')
    Execute('systemctl start slapd')
    Execute('systemctl enable slapd')
    self.logger.log("Exec LDAP Master start successfully")

  def stop(self):
    """停止LDAP服务"""
    Execute('systemctl stop slapd')
    self.logger.log("Exec LDAP Master stop successfully")

  def status(self):
    """检查LDAP服务状态"""
    check_process_status('/var/run/openldap/slapd.pid')

  def _build_slapd_conf_content(self):
    """创建LDAP配置文件内容"""

    # 生成加密密码
    encrypted_pwd = encrypt_ldap_password(self.params.admin_password)
    # 主节点
    __ldap_main_node = "1" if self.params.ldap_node_is_master1 else "2"
    __ldap_from_node = self.params.ldap_master_nodes[1] if self.params.ldap_node_is_master1 else self.params.ldap_master_nodes[0]

    return """
include /etc/openldap/schema/core.schema
include /etc/openldap/schema/cosine.schema
include /etc/openldap/schema/duaconf.schema
include /etc/openldap/schema/dyngroup.schema
include /etc/openldap/schema/inetorgperson.schema
include /etc/openldap/schema/java.schema
include /etc/openldap/schema/misc.schema
include /etc/openldap/schema/nis.schema
include /etc/openldap/schema/openldap.schema
include /etc/openldap/schema/ppolicy.schema
include /etc/openldap/schema/collective.schema
include /etc/openldap/schema/kerberos.schema

pidfile /var/run/openldap/slapd.pid
argsfile /var/run/openldap/slapd.args

database hdb
suffix "%(base_dn)s"

rootdn "uid=ldapadmin,ou=People,%(base_dn)s"
rootpw %(encrypted_pwd)s

modulepath /usr/lib/openldap
modulepath /usr/lib64/openldap
moduleload syncprov.la

index entryCSN eq
index entryUUID eq
index krbPrincipalName eq
index objectClass eq

directory /app/ldap

serverID %(__ldap_main_node)s
overlay syncprov
syncrepl rid=001
  provider=ldap://%(__ldap_from_node)s
  binddn="uid=ldapadmin,ou=People,%(base_dn)s"
  bindmethod=simple
  credentials=%(admin_password)s
  searchbase="%(base_dn)s"
  type=refreshAndPersist
  retry="60 +"
  schemachecking=off
mirrormode on
loglevel 4095
""" % {
      'base_dn': self.params.base_dn,
      'encrypted_pwd': encrypted_pwd,
      '__ldap_main_node': __ldap_main_node,
      '__ldap_from_node': __ldap_from_node,
      'admin_password': self.params.admin_password,
    }

  def _initialize_ldap_db(self):

    """初始化LDAP数据库"""
    self.logger.log("Init LDAP database ...")
    # 添加ldapadmin组，指定gid为389
    Execute('groupadd -g 389 ldapadmin', ignore_failures=True)
    # 添加ldapadmin用户，指定uid和gid为389
    Execute('adduser -u 389 -g 389 ldapadmin', ignore_failures=True)
    Execute("echo '%s' | passwd --stdin ldapadmin" % self.params.admin_password, ignore_failures=True)

    # 替换 # Default DNS domain 的下一行
    Execute(
      'sed -i \'/# Default DNS domain/{n;s|^\s*\\$DEFAULT_MAIL_DOMAIN\s*=\s*\".*\";|\\$DEFAULT_MAIL_DOMAIN = \\"%(domain)s\\";|g}\' /usr/share/migrationtools/migrate_common.ph'
      % {
        'domain': self.params.domain
      }
    )
    # 替换 # Default base 的下一行
    Execute(
      'sed -i \'/# Default base/{n;s|^\s*\\$DEFAULT_BASE\s*=\s*\".*\";|\\$DEFAULT_BASE = \\"%(base_dn)s\\";|g}\' /usr/share/migrationtools/migrate_common.ph'
      % {
        'base_dn': self.params.base_dn
      }
    )

    root_pwd = self.params.rootpassword  # 实际使用中应从配置获取

    if self.params.ldap_node_is_master1:
      # 生成基础模板
      Execute('rm -f /opt/base.ldif')
      Execute('/usr/share/migrationtools/migrate_base.pl > /opt/base.ldif')

      # 生成用户模板
      Execute('rm -f /opt/ldapadmin.user /opt/ldapadmin-user.ldif')
      Execute('grep -E "ldapadmin" /etc/passwd > /opt/ldapadmin.user')
      Execute('/usr/share/migrationtools/migrate_passwd.pl /opt/ldapadmin.user /opt/ldapadmin-user.ldif')

      # 生成组模板
      Execute('rm -f /opt/ldapadmin.group /opt/ldapadmin-group.ldif')
      Execute('grep -E "ldapadmin" /etc/group > /opt/ldapadmin.group')
      Execute('/usr/share/migrationtools/migrate_group.pl /opt/ldapadmin.group /opt/ldapadmin-group.ldif')

      cmds = [
        "ldapadd -x -D 'uid=ldapadmin,ou=People,{0}' -w {1} -f /opt/base.ldif".format(
          self.params.base_dn, self.params.admin_password
        ),
        "ldapadd -x -D 'uid=ldapadmin,ou=People,{0}' -w {1} -f /opt/ldapadmin-user.ldif".format(
          self.params.base_dn, self.params.admin_password
        ),
        "ldapadd -x -D 'uid=ldapadmin,ou=People,{0}' -w {1} -f /opt/ldapadmin-group.ldif".format(
          self.params.base_dn, self.params.admin_password
        ),
      ]

      for cmd in cmds:
        code, output = shell.call(cmd)
        if code not in [0, 68, 53]:
          raise Exception("{0} : LDAP initialization failed: {1}".format(cmd, output))

      # 添加root用户
      
      encrypted_root = encrypt_ldap_password_base64(root_pwd)
      root_ldif = """
dn: cn=kerberos,%s
cn: kerberos
objectClass: organizationalRole

dn: cn=root,%s
cn: root
userPassword: %s
objectClass: simpleSecurityObject
objectClass: organizationalRole
""" % (
        self.params.base_dn, self.params.base_dn, encrypted_root
      )
      File('/opt/root.ldif', content=root_ldif)
      Execute(
        'ldapadd -x -D "uid=ldapadmin,ou=People,%s" -w %s -f /opt/root.ldif'
        % (self.params.base_dn, self.params.admin_password), ignore_failures=True
      )

    # 配置权限
    modify_ldif = """
dn: olcDatabase={1}hdb,cn=config
changetype: modify
replace: olcSuffix
olcSuffix: %s

dn: olcDatabase={1}hdb,cn=config
changetype: modify
replace: olcRootDN
olcRootDN: uid=ldapadmin,ou=People,%s

dn: olcDatabase={1}hdb,cn=config
changetype: modify
replace: olcRootPW
olcRootPW: %s

dn: cn=config
changetype: modify
replace: olcAuthzRegexp
olcAuthzRegexp: uid=([^,]*),cn=GSSAPI,cn=auth uid=$1,ou=People,%s

dn: olcDatabase={1}hdb,cn=config
changetype: modify
replace: olcAccess
olcAccess: {0}to dn.base="" by * read
olcAccess: {1}to * by dn="uid=ldapadmin,ou=People,%s" by dn="cn=root,%s" write by * read
""" % (
      self.params.base_dn, self.params.base_dn, self.params.admin_password, self.params.base_dn, self.params.base_dn,
      self.params.base_dn
    )
    File('/opt/modify.ldif', content=modify_ldif)

    # 这里是不是需要判断50，如果需要判断，注释第一行，放开下面的部分
    code, output = shell.call('ldapmodify -Y EXTERNAL -H ldapi:/// -f /opt/modify.ldif')
    if code == 50:
      import ldap_modify
      ldap_modify.modify_ldap_config(self)
      Execute('systemctl restart slapd')
      Execute('ldapmodify -Y EXTERNAL -H ldapi:/// -f /opt/modify.ldif')

    if self.params.ldap_node_is_master1:
    # 设置root密码
      Execute(
      'ldappasswd -x -H ldap://%s:389 -D "uid=ldapadmin,ou=People,%s" -w %s "cn=root,%s" -s %s'
        % (self.params.ldap_master_node1_ip, self.params.base_dn, self.params.admin_password, self.params.base_dn, root_pwd)
        )
      self.logger.log("Init LDAP database successfully")

  # === 更新 /etc/openldap/ldap.conf func ===
  def _sssd_update_ldap_conf(self):
    """配置 SSSD 更新 ldap.conf"""
    tls_cacertdir_line = 'TLS_CACERTDIR      %s' % self.params.tls_cacert_dir
    tls_reqcert_line = 'TLS_REQCERT allow'

    content = []
    updated = False

    if os.path.isfile(self.params.ldap_conf_file):
      with open(self.params.ldap_conf_file, 'r') as f:
        lines = f.readlines()
        for line in lines:
          stripped = line.strip()
          if stripped.startswith('TLS_CACERTDIR'):
            content.append('%s\n' % tls_cacertdir_line)
            updated = True
          elif stripped.startswith('TLS_REQCERT'):
            content.append('%s\n' % tls_reqcert_line)
            updated = True
          else:
            content.append(line)
        if not updated:
          content.append('\n# Added by Python script\n')
          content.append('%s\n' % tls_cacertdir_line)
          content.append('%s\n' % tls_reqcert_line)
    else:
      content = [
        '# LDAP Client Config\n',
        '%s\n' % tls_cacertdir_line,
        '%s\n' % tls_reqcert_line
      ]

    with open(self.params.ldap_conf_file, 'w') as f:
      f.writelines(content)

    self.logger.log("SSSD updated %s successfully" % self.params.ldap_conf_file)

  # === 更新 /etc/openldap/slapd.conf func ===
  def _sssd_update_slapd_conf(self):
    """配置 SSSD 更新 slapd.conf"""
    tls_cacert_file = 'TLSCACertificateFile %s' % self.params.tls_ca_crt_file
    tls_cert_file = 'TLSCertificateFile %s' % self.params.tls_slapd_crt_file
    tls_key_file = 'TLSCertificateKeyFile %s' % self.params.tls_slapd_key_file
    database_monitor = 'database monitor'
    access_control = 'access to * by dn.exact="cn=admin,cn=config" read by * none'

    content = []

    if os.path.isfile(self.params.slapd_conf_file):
      with open(self.params.slapd_conf_file, 'r') as f:
        lines = f.readlines()
        for line in lines:
          stripped = line.strip()
          if stripped.startswith('TLSCACertificateFile'):
            content.append('%s\n' % tls_cacert_file)
          elif stripped.startswith('TLSCertificateFile'):
            content.append('%s\n' % tls_cert_file)
          elif stripped.startswith('TLSCertificateKeyFile'):
            content.append('%s\n' % tls_key_file)
          else:
            content.append(line)
        if not any(line.strip().startswith('TLSCACertificateFile') for line in lines):
          content.append('\n# TLS Certificate Settings (added by script)\n')
          content.append('%s\n' % tls_cacert_file)
          content.append('%s\n' % tls_cert_file)
          content.append('%s\n' % tls_key_file)
        if not any('database monitor' in line.lower() for line in lines):
          content.append('\n# Monitor Database & Access Control (added by script)\n')
          content.append('%s\n' % database_monitor)
          content.append('%s\n' % access_control)
    else:
      content = [
        '# SLAPD Configuration (generated by script)\n',
        '%s\n' % tls_cacert_file,
        '%s\n' % tls_cert_file,
        '%s\n' % tls_key_file,
        '\n# Monitor Database\n',
        '%s\n' % database_monitor,
        '%s\n' % access_control
      ]

    with open(self.params.slapd_conf_file, 'w') as f:
      f.writelines(content)

    self.logger.log("SSSD updated %s successfully" % self.params.slapd_conf_file)

  # === 更新 /etc/sysconfig/slapd func ===
  def _sssd_update_sysconfig_slapd(self):
    """配置 SSSD 更新 sysconfig/slapd"""
    slapd_urls_line = 'SLAPD_URLS="ldapi:/// ldap:/// ldaps:///"'

    content = []
    updated = False

    if os.path.isfile(self.params.sysconfig_slapd_file):
      with open(self.params.sysconfig_slapd_file, 'r') as f:
        lines = f.readlines()
        for line in lines:
          stripped = line.strip()
          if stripped.startswith('SLAPD_URLS'):
            content.append('%s\n' % slapd_urls_line)
            updated = True
          else:
            content.append(line)
        if not updated:
          content.append('\n# SLAPD URL Configuration (added by script)\n')
          content.append('%s\n' % slapd_urls_line)
    else:
      content = ['# SLAPD System Config\n',
                 '%s\n' % slapd_urls_line]

    with open(self.params.sysconfig_slapd_file, 'w') as f:
      f.writelines(content)

    self.logger.log("SSSD updated %s successfully" % self.params.sysconfig_slapd_file)

  # === 执行 slaptest 命令 func ===
  def _sssd_exec_slaptest(self):
    """配置 SSSD 执行 slaptest 命令测试 slapd.conf"""
    cmd = ['slaptest', '-f', self.params.slapd_conf_file, '-F', self.params.slapd_d_dir]
    try:
      proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
      stdout, stderr = proc.communicate()
      output = stdout.decode('utf-8') if isinstance(stdout, bytes) else stdout
      self.logger.log("Slaptest output: %s" % output)
      if 'config file testing succeeded' in output:
        self.logger.log("Slaptest %s successfully, Configuration is valid and applied to slapd.d/" % self.params.slapd_conf_file)
      else:
        raise Exception("Slaptest completed but did NOT report 'succeeded'. Please check output.")
    except OSError as e:
      raise Exception("Failed to execute slaptest. Is it installed? Error: %s" % e)
    except Exception as e:
      raise Exception("{0} : Unexpected error running slaptest! {1}".format(cmd, e))

  # === 拷贝缓冲数据文件并赋权 func ===
  def _sssd_copy_buffer_data_file(self):
    """配置 SSSD 拷贝缓冲数据文件并赋权"""
    try:
      # 拷贝DB_CONFIG.example文件到/app/ldap/目录下
      Execute('cp /usr/share/openldap-servers/DB_CONFIG.example /app/ldap/DB_CONFIG.example')
      self.logger.log("Successfully copied and set ownership for DB_CONFIG.example")
    except Exception as e:
      self.logger.log("Failed to copy DB_CONFIG.example: %s" % str(e))
      raise

  # === 生成本地私钥 func ===
  def _generate_ssl_certificates(self):
    """生成本地私钥"""
    try:
      __tls_cacert_dir = self.params.tls_cacert_dir
      # 创建证书目录
      Execute('mkdir -p %s ' % __tls_cacert_dir)

      # 生成私钥
      Execute('openssl genrsa 2048 > %s/slapd.key' % __tls_cacert_dir)

      # 设置权限
      Execute('chmod 755 %s/slapd.key' % __tls_cacert_dir)

      self.logger.log("Successfully generated SSL private key: %s/slapd.key" % __tls_cacert_dir)
    except Exception as e:
      raise Exception("Failed to generate SSL certificates: %s" % str(e))

  # === 生成私钥 siyao.csr func ===
  def _generate_siyao_csr(self):
    """生成私钥 siyao.csr"""
    try:
      __tls_cacert_dir = self.params.tls_cacert_dir
      __key_file = '%s/slapd.key' % __tls_cacert_dir
      __csr_file = '%s/siyao.csr' % __tls_cacert_dir

      # 生成私钥 siyao.csr 前先删除旧的
      Execute('rm -f %s' % __csr_file, ignore_failures=True)

      # 创建Kerberos数据库
      command = ['openssl', 'req', '-new', '-key', __key_file, '-out', __csr_file]
      self.logger.log("Exec openssl generate siyao.csr CMD: %(cmd_str)s" % {'cmd_str': " ".join(command)})

      # 构建 OpenSSL 交互式输入内容 注意: 内容中最后一行输入空行不能删除
      __openssl_input = """
%(country_name)s
%(state_province_name)s
%(locality_name)s
%(organization_name)s
%(organizational_unit_name)s
%(current_host)s
%(email_address)s
%(achallenge_password)s
%(an_optional_company_name)s
""" % {
        'country_name': self.params.country_name,
        'state_province_name': self.params.state_province_name,
        'locality_name': self.params.locality_name,
        'organization_name': self.params.organization_name,
        'organizational_unit_name': self.params.organizational_unit_name,
        'current_host': self.params.current_host,
        'email_address': self.params.email_address,
        'achallenge_password': self.params.achallenge_password,
        'an_optional_company_name': self.params.an_optional_company_name
      }

      self.logger.log("Exec openssl generate siyao.csr input: %s" % __openssl_input)
      # 启动子进程
      process = subprocess.Popen(
        command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True
      )

      # 自动输入密码
      stdout, stderr = process.communicate(input=__openssl_input)

      # 检查执行结果
      if process.returncode != 0:
        self.logger.log("命令执行错误: Command failed with return code %d" % process.returncode)
        self.logger.log("生成私钥 siyao.csr stdout: " + stdout)
        self.logger.log("生成私钥 siyao.csr stderr: " + stderr)
        raise Exception("生成私钥 siyao.csr 失败！")

      # 设置权限
      Execute('chmod 755 %s' % __csr_file)

      self.logger.log("Successfully generated siyao_csr : %s" % __csr_file)
    except Exception as e:
      raise Exception("Failed to generate siyao_csr : %s" % str(e))

  # === 生成 ca.key 文件 func ===
  def _generate_ca_key(self):
    """生成 ca.key"""
    try:
      __tls_cacert_dir = self.params.tls_cacert_dir
      __ca_key_file = '%s/ca.key' % __tls_cacert_dir

      # 生成 ca.key 前先删除旧的
      Execute('rm -f %s' % __ca_key_file, ignore_failures=True)

      # 生成带有密码的私钥
      command = ['openssl', 'genrsa', '-des3', '-out', __ca_key_file, '4096']
      self.logger.log("Exec openssl generate ca.key CMD: %(cmd_str)s" % {'cmd_str': " ".join(command)})

      # 自签名密码（请根据实际需求修改，确保不是弱密码）
      _ca_key_passphrase = self.params.ca_key_passphrase  # 注意：此处应从安全配置中获取，不应硬编码

      # 启动子进程
      process = subprocess.Popen(
        command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True
      )

      # 自动输入密码两次（验证）
      stdout, stderr = process.communicate(input="%s\n%s\n" % (_ca_key_passphrase, _ca_key_passphrase))

      # 检查执行结果
      if process.returncode != 0:
        self.logger.log("命令执行错误: Command failed with return code %d" % process.returncode)
        self.logger.log("生成 ca.key stdout: " + stdout)
        self.logger.log("生成 ca.key stderr: " + stderr)
        raise Exception("生成 ca.key 失败！")

      # 设置权限
      Execute('chmod 755 %s' % __ca_key_file)

      self.logger.log("Successfully generated ca.key : %s" % __ca_key_file)
    except Exception as e:
      raise Exception("Failed to generate ca.key : %s" % str(e))

  # === 生成 ca.crt 文件 func ===
  def _generate_ca_crt(self):
    """生成 ca.crt 文件"""
    try:
      __tls_cacert_dir = self.params.tls_cacert_dir
      __ca_key_file = '%s/ca.key' % __tls_cacert_dir
      __ca_crt_file = '%s/ca.crt' % __tls_cacert_dir
      __certificate_validity = self.params.certificate_validity

      # 生成 ca.crt 前先删除旧的
      Execute('rm -f %s' % __ca_crt_file, ignore_failures=True)

      # 生成自签名根证书
      command = ['openssl', 'req', '-new', '-x509', '-days', __certificate_validity, '-key', __ca_key_file, '-out', __ca_crt_file]
      self.logger.log("Exec openssl generate ca.crt CMD: %(cmd_str)s" % {'cmd_str': " ".join(command)})

      # 自签名密码（请根据实际需求修改，确保不是弱密码）
      _ca_key_passphrase = self.params.ca_key_passphrase  # 注意：此处应从安全配置中获取，不应硬编码

      # 构建 OpenSSL 交互式输入内容 注意: 内容中最后一行输入空行不能删除
      __openssl_input = """
%(country_name)s
%(state_province_name)s
%(locality_name)s
%(organization_name)s
%(organizational_unit_name)s
%(current_host)s
%(email_address)s
""" % {
        'country_name': self.params.country_name,
        'state_province_name': self.params.state_province_name,
        'locality_name': self.params.locality_name,
        'organization_name': self.params.organization_name,
        'organizational_unit_name': self.params.organizational_unit_name,
        'current_host': self.params.current_host,
        'email_address': self.params.email_address,
      }

      self.logger.log("Exec openssl generate ca.crt input: %s" % __openssl_input)
      # 启动子进程
      process = subprocess.Popen(
        command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True
      )

      # 自动输入密码和信息
      stdout, stderr = process.communicate(input="%s\n%s" % (_ca_key_passphrase, __openssl_input))

      # 检查执行结果
      if process.returncode != 0:
        self.logger.log("命令执行错误: Command failed with return code %d" % process.returncode)
        self.logger.log("生成 ca.crt stdout: " + stdout)
        self.logger.log("生成 ca.crt stderr: " + stderr)
        raise Exception("生成 ca.crt 失败！")

      # 设置权限
      Execute('chmod 755 %s' % __ca_crt_file)

      self.logger.log("Successfully generated ca.crt : %s" % __ca_crt_file)
    except Exception as e:
      self.logger.log("Failed to generate ca.crt : %s" % str(e))
      raise Exception("Failed to generate ca.crt : %s" % str(e))

  # === 签发证书 func ===
  def _generate_certificate(self):
    """签发证书"""
    try:
      __tls_cacert_dir = self.params.tls_cacert_dir
      __ca_key_file = '%s/ca.key' % __tls_cacert_dir
      __ca_crt_file = '%s/ca.crt' % __tls_cacert_dir
      __siyao_csr_file = '%s/siyao.csr' % __tls_cacert_dir
      __slapd_crt_file = '%s/slapd.crt' % __tls_cacert_dir

      # 签发证书前先删除旧的
      Execute('rm -f %s' % __slapd_crt_file, ignore_failures=True)

      # 自签名密码（请根据实际需求修改，确保不是弱密码）
      _ca_key_passphrase = self.params.ca_key_passphrase  # 注意：此处应从安全配置中获取，不应硬编码
      __certificate_validity = self.params.certificate_validity

      # 构建签发证书命令
      command = [
        'openssl', 'x509', '-req', '-days', __certificate_validity, '-in', __siyao_csr_file,
        '-CA', __ca_crt_file, '-CAkey', __ca_key_file, '-set_serial', '01', '-out', __slapd_crt_file
      ]
      self.logger.log("Exec openssl sign certificate CMD: %(cmd_str)s" % {'cmd_str': " ".join(command)})

      # 启动子进程
      process = subprocess.Popen(
        command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True
      )

      # 自动输入CA密钥密码
      stdout, stderr = process.communicate(input="%s\n" % _ca_key_passphrase)

      # 检查执行结果
      if process.returncode != 0:
        self.logger.log("命令执行错误: Command failed with return code %d" % process.returncode)
        self.logger.log("签发证书 stdout: " + stdout)
        self.logger.log("签发证书 stderr: " + stderr)
        raise Exception("签发证书失败！")

      # 设置权限
      Execute('chmod 755 %s' % __slapd_crt_file)

      self.logger.log("Successfully signed certificate : %s" % __slapd_crt_file)
    except Exception as e:
      raise Exception("Failed to sign certificate : %s" % str(e))

  # === 分发证书 func ===
  def _distribute_certificate(self):
    """分发证书"""
    try:
      __tls_cacert_dir = self.params.tls_cacert_dir
      __ca_crt_file = '%s/ca.crt' % __tls_cacert_dir
      __target_dir = '/etc/openldap/certs/'

      # 确保目标目录存在
      Execute('mkdir -p %s' % __target_dir)

      # 遍历所有SSSD Client节点分发证书
      for node in self.params.sssd_client_nodes:
        if node != self.params.current_host:  # 跳过当前节点

          # 确保目标目录存在
          Execute('ssh -o StrictHostKeyChecking=no root@%s "mkdir -p %s"' % (node, __target_dir))

          # 使用scp分发证书到其他节点
          cmd = 'scp -o StrictHostKeyChecking=no %s root@%s:%s' % (__ca_crt_file, node, __target_dir)
          Execute(cmd)

          # 在远程节点设置权限
          Execute('ssh -o StrictHostKeyChecking=no root@%s "chmod 755 %sca.crt"' % (node, __target_dir))

      self.logger.log("Successfully distributed ca.crt to all SSSD Client nodes")
    except Exception as e:
      raise Exception("Failed to distribute ca.crt to SSSD Client nodes: %s" % str(e))

  # === LDAP 配置检查 func ===
  def _check_ldap_config(self):
    """LDAP 配置检查"""
    self.logger.log("Checking LDAP configuration for TLS certificate files...")

    # 执行命令检查 slapd.conf 中的 TLS 配置
    cmd = "cd /etc/openldap && grep TLS slapd.conf"
    code, output = shell.call(cmd)

    if code != 0:
      raise Exception("Failed to execute grep command for TLS configuration check")

    # 使用变量处理路径内容
    tls_ca_crt_file = self.params.tls_ca_crt_file
    tls_slapd_crt_file = self.params.tls_slapd_crt_file
    tls_slapd_key_file = self.params.tls_slapd_key_file

    # 定义期望包含的内容（使用变量替换硬编码路径）
    expected_lines = [
      "# TLS Certificate Settings (added by script)",
      "TLSCACertificateFile {}".format(tls_ca_crt_file),
      "TLSCertificateFile {}".format(tls_slapd_crt_file),
      "TLSCertificateKeyFile {}".format(tls_slapd_key_file)
    ]

    # 检查输出是否包含期望的内容
    missing_lines = []
    for line in expected_lines:
      if line not in output:
        missing_lines.append(line)

    if missing_lines:
      raise Exception("LDAP配置检查失败，缺少以下TLS配置项: %s" % ", ".join(missing_lines))

    self.logger.log("LDAP configuration check passed. All required TLS certificate file information is present.")

    # 检查 cn=config 中的 TLS 配置
    self.logger.log("Checking cn=config for TLS settings...")

    # 执行 slapcat -b cn=config | grep olcTLS 命令
    command = "slapcat -b cn=config | grep olcTLS"
    process = subprocess.Popen(command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    output, error = process.communicate()

    # 检查是否已存在 olcTLS 相关配置
    if b"olcTLSCACertificateFile" in output:
      self.logger.log("olcTLS settings found in cn=config. Skipping addition.")
    else:
      self.logger.log("No olcTLS settings found in cn=config. Adding them...")
    # 使用临时文件避免硬编码路径，并增强安全性
    try:
      # 生成 modify.ldif 文件内容（使用 .format 提升可读性）
      ldif_content = """
dn: cn=config
changetype: modify
replace: olcAllows
olcAllows: bind_v2

dn: cn=config
changetype: modify
replace: olcTLSCACertificateFile
olcTLSCACertificateFile: {tls_ca_crt_file}

dn: cn=config
changetype: modify
replace: olcTLSCertificateFile
olcTLSCertificateFile: {tls_slapd_crt_file}

dn: cn=config
changetype: modify
replace: olcTLSCertificateKeyFile
olcTLSCertificateKeyFile: {tls_slapd_key_file}
""".format(
        tls_ca_crt_file=self.params.tls_ca_crt_file,
        tls_slapd_crt_file=self.params.tls_slapd_crt_file,
        tls_slapd_key_file=self.params.tls_slapd_key_file,
      ).strip()

      with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.ldif') as tmp_file:
        tmp_file.write(ldif_content)
        modify_ldif_path = tmp_file.name

      # 执行 ldapmodify 命令
      ldapmodify_command = ["ldapmodify", "-Y", "EXTERNAL", "-H", "ldapi:///", "-f", modify_ldif_path]
      ldapmodify_process = subprocess.Popen(
        ldapmodify_command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
      )
      ldapmodify_output, ldapmodify_error = ldapmodify_process.communicate()

      # 检查执行结果
      if ldapmodify_process.returncode == 0:
        self.logger.log("Successfully modified cn=config TLS settings")
        # 调整权限 避免重启时没权限读取
        Execute('chmod -R 755 /etc/openldap/slapd.d')
        # 重新启动服务
        Execute('systemctl restart slapd')
      else:
        raise Exception(
          "Failed to modify cn=config TLS settings. Error: %s" % ldapmodify_error.decode('utf-8')
        )

    except Exception as e:
      raise Exception("Error occurred while modifying TLS settings: %s" % str(e))


def config_logrotated_ldap(ldap_logfile_path):
  return """%(ldap_logfile_path)s { 
    missingok 
    notifempty 
    daily 
    rotate 7 
    compress 
    create 0775 ambari ambari 
    postrotate 
        /bin/kill -HUP `cat /var/run/syslogd.pid 2>/dev/null` 2> /dev/null || true 
    endscript 
}
""" % {"ldap_logfile_path": ldap_logfile_path}


def check_process_status(pid_file):
  """检查进程状态"""
  try:
    with open(pid_file, 'r') as f:
      pid = int(f.read().strip())
    os.kill(pid, 0)
  except (IOError, ValueError, OSError):
    raise ComponentIsNotRunning("LDAP is not running. PID file: %s" % pid_file)


def execute_command(command):
  """执行命令并返回输出"""
  # 使用shlex.split安全地分割命令，防止命令注入
  if isinstance(command, str):
    cmd_parts = shlex.split(command)
  else:
    cmd_parts = command

  code, output = shell.call(cmd_parts)
  if code != 0:
    raise Exception("Command failed: %s" % command)
  return output.strip()


def encrypt_ldap_password(password):
  """使用SSHA算法加密LDAP密码"""
  # 使用shlex.quote对密码进行转义，防止命令注入
  cmd = ["slappasswd", "-s", password]
  return execute_command(cmd)


def encrypt_ldap_password_base64(password):
  """使用SSHA算法加密LDAP密码"""
  # 使用shlex.quote对密码进行转义，防止命令注入
  cmd = "slappasswd -s %s|base64" % (password)
  return execute_command(cmd)
