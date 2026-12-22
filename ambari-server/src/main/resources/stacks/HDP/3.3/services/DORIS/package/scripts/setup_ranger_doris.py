#!/usr/bin/env python
"""
Licensed to the Apache Software Foundation (ASF) under one
or more contributor license agreements.  See the NOTICE file
distributed with this work for additional information
regarding copyright ownership.  The ASF licenses this file
to you under the Apache License, Version 2.0 (the
"License"); you may not use this file except in compliance
with the License.  You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

"""
from resource_management.core.logger import Logger
from resource_management.libraries.functions.setup_ranger_plugin_xml import setup_ranger_plugin
from resource_management.libraries.resources.xml_config import XmlConfig

def setup_ranger_doris(upgrade_type=None, service_name="doris_fe"):
  import params

  if params.enable_ranger_doris:

    stack_version = None

    if upgrade_type is not None:
      stack_version = params.version

    if params.retryAble:
      Logger.info("doris: Setup ranger: command retry enables thus retrying if ranger admin is down !")
    else:
      Logger.info("doris: Setup ranger: command retry not enabled thus skipping if ranger admin is down !")

    if params.xa_audit_hdfs_is_enabled :
      try:
        params.HdfsResource("/ranger/audit",
                           type="directory",
                           action="create_on_execute",
                           owner=params.doris_user,
                           group=params.user_group,
                           mode=0755,
                           recursive_chmod=True
        )
        params.HdfsResource("/ranger/audit/doris",
                           type="directory",
                           action="create_on_execute",
                           owner=params.doris_user,
                           group=params.user_group,
                           mode=0700,
                           recursive_chmod=True
        )
  
        params.HdfsResource(None, action="execute")
      except Exception, err:
        Logger.exception("Audit directory creation in HDFS for doris Ranger plugin failed with error:\n{0}".format(err))

    api_version = 'v2'

    setup_ranger_plugin('doris-fe', 'doris', params.previous_jdbc_jar, params.downloaded_custom_connector,
                        params.driver_curl_source, params.driver_curl_target, params.java_home,
                        params.repo_name, params.doris_ranger_plugin_repo,
                        params.ranger_env, params.ranger_plugin_properties,
                        params.policy_user, params.policymgr_mgr_url,
                        params.enable_ranger_doris, conf_dict=params.doris_fe_conf_dir,
                        component_user=params.doris_user, component_group=params.user_group, cache_service_list=['doris'],
                        plugin_audit_properties=params.config['configurations']['ranger-doris-audit'], plugin_audit_attributes=params.config['configurationAttributes']['ranger-doris-audit'],
                        plugin_security_properties=params.config['configurations']['ranger-doris-security'], plugin_security_attributes=params.config['configurationAttributes']['ranger-doris-security'],
                        plugin_policymgr_ssl_properties=params.config['configurations']['ranger-doris-policymgr-ssl'], plugin_policymgr_ssl_attributes=params.config['configurationAttributes']['ranger-doris-policymgr-ssl'],
                        component_list=['doris_fe'], audit_db_is_enabled=params.xa_audit_db_is_enabled,
                        credential_file=params.credential_file, xa_audit_db_password=params.xa_audit_db_password,
                        ssl_truststore_password=params.ssl_truststore_password, ssl_keystore_password=params.ssl_keystore_password,
                        stack_version_override = stack_version, skip_if_rangeradmin_down= not params.retryAble, api_version=api_version,
                        is_security_enabled = params.security_enabled,
                        is_stack_supports_ranger_kerberos = params.stack_supports_ranger_kerberos if params.security_enabled else None,
                        component_user_principal=params.doris_user_principal_name if params.security_enabled else None,
                        component_user_keytab=params.doris_user_keytab if params.security_enabled else None)


  else:
    Logger.info('Ranger doris plugin is not enabled')
