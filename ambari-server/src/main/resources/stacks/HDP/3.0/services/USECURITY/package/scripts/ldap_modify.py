#!/usr/bin/env python2
# -*- coding: utf-8 -*-
import os
import re

# ===== 配置参数 =====
LDAP_CONFIG_DIR = "/etc/openldap/slapd.d/cn=config"
CONFIG_FILES = {
  "hdb": "olcDatabase={1}hdb.ldif",  # 主数据库配置
  "config": "olcDatabase={0}config.ldif",  # 全局配置
  "module": "cn=module{0}.ldif"  # 模块配置
}

# BACKUP_DIR = "/etc/openldap/slapd.d_backup"    # 备份目录

# ===== 核心修改逻辑 =====
def modify_ldap_config(self):
  # 1. 备份原始配置 [确保安全]
  # if not os.path.exists(BACKUP_DIR):
  #    os.makedirs(BACKUP_DIR)
  #    for key, filename in CONFIG_FILES.items():
  #        src = os.path.join(LDAP_CONFIG_DIR, filename)
  #        if os.path.exists(src):
  #            filename = os.path.basename(src)
  #            backup_path = os.path.join(BACKUP_DIR, filename + ".bak")
  #            shutil.copy2(src, backup_path)

  # 2. 修改 olcDatabase={1}hdb.ldif
  hdb_path = os.path.join(LDAP_CONFIG_DIR, CONFIG_FILES["hdb"])
  if os.path.exists(hdb_path):
    with open(hdb_path, "r+") as f:
      content = f.read()

      olc_access_is_in_hdb_content = "olcAccess: {0}to dn.base" in content
      self.logger.log("olc_access_is_in_hdb_content : %s" % olc_access_is_in_hdb_content)

      new_access = """
olcAccess: {0}to dn.base="" by * read
olcAccess: {1}to * by dn="uid=ldapadmin,ou=People,%(base_dn)s" by dn="cn=root,%(base_dn)s" write by * read
""" % {
        "base_dn": self.params.base_dn
      }

      # 添加ACL规则
      if olc_access_is_in_hdb_content:
        content = re.sub(r'(olcAccess:.*?\n)', r'\1' + new_access, content, count=1)
      else:
        content += '\n' + new_access

      # 替换modifiersName
      modifiers_name_replace = (
        "# modifiersName: cn=config\n"
        "modifiersName: gidNumber=0+uidNumber=0,cn=peercred,cn=external,cn=auth"
      )
      content = re.sub(
        r'modifiersName: cn=config',
        modifiers_name_replace,
        content
      )
      f.seek(0)
      f.write(content)
      f.truncate()

  # 3. 修改 olcDatabase={0}config.ldif
  config_path = os.path.join(LDAP_CONFIG_DIR, CONFIG_FILES["config"])
  if os.path.exists(config_path):
    with open(config_path, "r+") as f:
      content = f.read()

      olc_access_is_in_module_content = "olcAccess: {0}to *  by * none" in content
      self.logger.log("olc_access_is_in_config_content : %s" % olc_access_is_in_module_content)

      # 替换ACL规则
      new_acl = """
olcAccess: {0}to * by dn.base="gidNumber=0+uidNumber=0,cn=peercred,cn=external,cn=auth" manage by * none
"""
      if olc_access_is_in_module_content:
        content = re.sub(r'olcAccess: \{0}to \*.*?by \* none', new_acl.strip(), content, count=1, flags=re.DOTALL)
      else:
        content += '\n' + new_access

      f.seek(0)
      f.write(content)
      f.truncate()

  # 4. 修改 cn=module{0}.ldif
  module_path = os.path.join(LDAP_CONFIG_DIR, CONFIG_FILES["module"])
  if os.path.exists(module_path):
    with open(module_path, "r+") as f:
      content = f.read()
      new_module_acl = """
olcAccess: {0}to * by dn.base="gidNumber=0+uidNumber=0,cn=peercred,cn=external,cn=auth" read by dn.base="cn=Manager,dc=my-domain,dc=com" read by * none
""" % {
        "base_dn": self.params.base_dn
      }

      olc_access_is_in_module_content = "olcAccess: {0}to * by" in content
      self.logger.log("olc_access_is_in_module_content : %s" % olc_access_is_in_module_content)

      # 添加ACL规则
      if olc_access_is_in_module_content:
        self.logger.log("cz olcAccess")
      else:
        content += '\n' + new_module_acl

      f.seek(0)
      f.write(content)
      f.truncate()
