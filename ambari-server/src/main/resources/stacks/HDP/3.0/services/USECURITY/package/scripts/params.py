#!/usr/bin/env python
# -*- coding: utf-8 -*-

from resource_management.libraries.script.script import Script
import platform
import os

# 获取全局配置对象
config = Script.get_config()


def get_os_type():
  try:
    # 方法 1：优先读取 /etc/os-release（推荐，支持Kylin、CentOS、RedFlag、Ubuntu等）
    if os.path.exists('/etc/os-release'):
      with open('/etc/os-release', 'r') as f:
        os_release = {}
        for line in f:
          line = line.strip()
          if line and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            os_release[key] = value.strip('"\'')  # 去掉可能的引号

        # 这里存在逻辑，红旗系统类型分 asianux 和 centos 两种，这里根据 NAME 先进行识别
        os_name = os_release.get('NAME').lower()
        if os_name.startswith('redflag') or os_name.startswith('asianux'):
          return "redflag"

        # 获取 ID，比如 centos、kylin、redflag、ubuntu、rhel
        os_id = os_release.get('ID', '').lower()  # 转为小写，方便比较
        if os_id.startswith('asianux'):  # 红旗系统识别出来的ID是 asianux
          return "redflag"
        elif os_id.startswith("kylin"):
          return "kylin"
        return os_id

    # 方法 2：如果 /etc/os-release 不存在，尝试通过 platform 模块（有限支持）
    system = platform.system().lower()
    if system == 'linux':
      # 旧系统可能没有 os-release，尝试通过 /etc/centos-release、/etc/redhat-release 等文件识别
      if os.path.exists('/etc/kylin-release'):
        return 'kylin'
      elif os.path.exists('/etc/redflag-release'):
        return 'redflag'
      elif os.path.exists('/etc/centos-release'):
        return 'centos'
      elif os.path.exists('/etc/redhat-release'):
        return 'rhel'
      elif os.path.exists('/etc/lsb-release'):
        return 'ubuntu'  # 可能，但不一定准确
      else:
        return 'linux'  # 未知的 Linux
    elif system == 'windows':
      return 'windows'
    elif system == 'darwin':
      return 'macos'
    else:
      return 'unknown'
  except Exception as e:
    print("[WARNING] Could not detect OS type: %s" % e)
    return 'unknown'


# 直接从配置中提取参数
domain = config['configurations']['ldap-config']['domain']
admin_password = config['configurations']['ldap-config']['admin_password']
os_type = get_os_type()
arch = platform.machine()
rootpassword = config['configurations']['ldap-config']['rootpassword']

realm = config['configurations']['kerberos-config']['realm']
kdc_master_key = config['configurations']['kerberos-config']['kdc_master_key']
admin_pwd = config['configurations']['kerberos-config']['admin_pwd']

# 计算派生属性
domain_parts = domain.split('.')
base_dn = "dc=" + ",dc=".join(domain_parts)

# 当前节点名，使用 Ambari 提供的 hostname
current_host = config['agentLevelParams']['hostname']

# LDAP 节点信息
ldap_master_nodes = config['clusterHostInfo']['a01_ldap_master_hosts']
ldap_master_nodes.sort()
ldap_node_is_master1 = (current_host == ldap_master_nodes[0]) if ldap_master_nodes else False
ldap_master_node1_ip = ldap_master_nodes[0] if ldap_master_nodes and len(ldap_master_nodes) > 0 else None
ldap_master_node2_ip = ldap_master_nodes[1] if ldap_master_nodes and len(ldap_master_nodes) > 1 else ldap_master_node1_ip

# KDC 节点信息
kdc_master_nodes = config['clusterHostInfo']['a11_kdc_master_hosts']
kdc_master_nodes.sort()
kdc_node_is_master1 = (current_host == kdc_master_nodes[0]) if kdc_master_nodes else False
kdc_master_node1_ip = kdc_master_nodes[0] if kdc_master_nodes and len(kdc_master_nodes) > 0 else None
kdc_master_node2_ip = kdc_master_nodes[1] if kdc_master_nodes and len(kdc_master_nodes) > 1 else kdc_master_node1_ip

# KAdmin 节点信息
kadmin_master_nodes = config['clusterHostInfo']['a12_kadmin_master_hosts']
kadmin_master_nodes.sort()
kdc_node_is_master1 = (current_host == kadmin_master_nodes[0]) if kadmin_master_nodes else False
kadmin_master_node1_ip = kadmin_master_nodes[0] if kadmin_master_nodes and len(kadmin_master_nodes) > 0 else None
kadmin_master_node2_ip = kadmin_master_nodes[1] if kadmin_master_nodes and len(kadmin_master_nodes) > 1 else kadmin_master_node1_ip

# Ambari 服务器信息
ambari_host = config['clusterHostInfo']['ambari_server_host']
ambari_port = config['ambariServerProperties']['client.api.port']

# Kerberos 认证信息（使用安全的get方法）
kerberos_config = config.get('kerberos', {})
kinit_path = kerberos_config.get('kinit_path_local')
keytab = kerberos_config.get('spnego_keytab')
principal = kerberos_config.get('spnego_principal')

# Namenode 节点信息
namenode_nodes = config['clusterHostInfo']['namenode_hosts']
namenode_nodes.sort()

# Hive 节点信息
hive_server2_nodes = config['clusterHostInfo']['hive_server_hosts']
hive_server2_nodes.sort()

# SSSD 配置
## sshd 客户端节点
sssd_client_nodes = config['clusterHostInfo']['a21_sssd_client_hosts']
ldap_search_base = config['configurations']['sssd-config'].get('ldap_search_base', 'ou=People,%s' % base_dn)
ldap_default_bind_dn = config['configurations']['sssd-config'].get('ldap_default_bind_dn', 'uid=ldapadmin,ou=People,%s' % base_dn)
ldap_default_authtok = config['configurations']['sssd-config'].get('ldap_default_authtok', admin_password)
## --- 配置文件路径 ---
ldap_conf_file = "/etc/openldap/ldap.conf"
slapd_conf_file = "/etc/openldap/slapd.conf"
sysconfig_slapd_file = "/etc/sysconfig/slapd"
slapd_d_dir = "/etc/openldap/slapd.d"
## --- TLS 证书路径（请确保这些文件已存在！）---
tls_cacert_dir = "/etc/openldap/certs"
tls_ca_crt_file = "%s/ca.crt" % tls_cacert_dir
tls_slapd_crt_file = "%s/slapd.crt" % tls_cacert_dir
tls_slapd_key_file = "%s/slapd.key" % tls_cacert_dir
## sssd-config 配置文件
ssd_conf_dir = config['configurations']['sssd-config'].get('ssd_conf_dir', '/etc/sssd')
sssd_conf_file = "%s/sssd.conf" % ssd_conf_dir
country_name = config['configurations']['sssd-config'].get('country_name', 'CN')
state_province_name = config['configurations']['sssd-config'].get('state_province_name', 'Beijing')
locality_name = config['configurations']['sssd-config'].get('locality_name', 'Beijing')
organization_name = config['configurations']['sssd-config'].get('organization_name', 'PSBC')
organizational_unit_name = config['configurations']['sssd-config'].get('organizational_unit_name', 'BDP')
email_address = config['configurations']['sssd-config'].get('email_address', '')
achallenge_password = config['configurations']['sssd-config'].get('achallenge_password', '')
an_optional_company_name = config['configurations']['sssd-config'].get('an_optional_company_name', '')
ca_key_passphrase = config['configurations']['sssd-config'].get('ca_key_passphrase', 'Bdp@202510')
certificate_validity = config['configurations']['sssd-config'].get('certificate_validity', '36500')
