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
from random import lognormvariate
from resource_management import *
from resource_management.libraries.script.script import Script
from resource_management.libraries.functions.default import default
from resource_management.libraries.functions.expect import expect
from resource_management.libraries.functions.get_architecture import get_architecture
from resource_management.libraries.functions.stack_features import check_stack_feature, get_stack_feature_version
import os
import status_params
from resource_management.libraries.functions.setup_ranger_plugin_xml import generate_ranger_service_config
from resource_management.libraries.functions.setup_ranger_plugin_xml import get_audit_configs



# server configurations
config = Script.get_config()
Logger.info("Default system config:" + str(config))

service_packagedir = os.path.realpath(__file__).split('/scripts')[0]
config = Script.get_config()
tmp_dir = Script.get_tmp_dir()

architecture = get_architecture()

# Stack info
stack_version_unformatted = str(config['clusterLevelParams']['stack_version'])
stack_version_formatted = format_stack_version(stack_version_unformatted)
stack_root = Script.get_stack_root()
stack_name = default("/hostLevelParams/stack_name", None)
component_directory = status_params.component_directory
user_group = config['configurations']['cluster-env']['user_group']
ozone_home = format("{stack_root}/current/{component_directory}")
ozone_conf_dir = format("{stack_root}/current/{component_directory}/etc/hadoop")

ambari_server_hostname = config['ambariLevelParams']['ambari_server_host']
current_host_name = config['agentLevelParams']['hostname']

# ozone Configurations
ozone_log_dir_prefix = config['configurations']['ozone-env']['ozone_log_dir_prefix']
ozone_pid_dir_prefix = config['configurations']['ozone-env']['ozone_pid_dir_prefix']
ozone_user = config['configurations']['ozone-env']['ozone_user']
root_user = "root"

user = ozone_user
ozone_pid_dir = format("{ozone_pid_dir_prefix}/{user}")
ozone_log_dir = format("{ozone_log_dir_prefix}/{user}")
ozone_om_pid_file = format("{ozone_pid_dir}/ozone-{user}-om.pid")
ozone_scm_pid_file = format("{ozone_pid_dir}/ozone-{user}-scm.pid")
ozone_datanode_pid_file = format("{ozone_pid_dir}/ozone-{user}-datanode.pid")
ozone_recon_pid_file = format("{ozone_pid_dir}/ozone-{user}-recon.pid")
ozone_s3g_pid_file = format("{ozone_pid_dir}/ozone-{user}-s3g.pid")

ozone_scm_db_dirs = config['configurations']['ozone-site']['ozone.scm.db.dirs']
ozone_metadata_dirs = config['configurations']['ozone-site']['ozone.metadata.dirs']

dfs_container_ratis_datanode_storage_dir = config['configurations']['ozone-site']['dfs.container.ratis.datanode.storage.dir']
ozone_scm_datanode_id_dir = config['configurations']['ozone-site']['ozone.scm.datanode.id.dir']
hdds_datanode_dir = config['configurations']['ozone-site']['hdds.datanode.dir']

ozone_recon_db_dir = config['configurations']['ozone-site']['ozone.recon.db.dir']
ozone_recon_om_db_dir = config['configurations']['ozone-site']['ozone.recon.om.db.dir']
ozone_om_ratis_storage_dir = config['configurations']['ozone-site']['ozone.om.ratis.storage.dir']


ozone_scm_init_file = format("{ozone_scm_db_dirs}/scm/current/VERSION")
ozone_scm_primordial_node_id = default('/configurations/ozone-site/ozone.scm.primordial.node.id', '' )
ozone_scm_ratis_enable = default('/configurations/ozone-site/ozone.scm.ratis.enable', False )
ozone_scm_ha_ratis_storage_dir = default('/configurations/ozone-site/ozone.scm.ha.ratis.storage.dir', '' )
ozone_scm_ha_ratis_snapshot_dir = default('/configurations/ozone-site/ozone.scm.ha.ratis.snapshot.dir', '' )

ozone_om_db_dirs = config['configurations']['ozone-site']['ozone.om.db.dirs']
ozone_om_init_file = format("{ozone_om_db_dirs}/om/current/VERSION")
ozone_om_ratis_enable = default('/configurations/ozone-site/ozone.om.ratis.enable', False )
# ozone_om_ha_ratis_storage_dir = default('/configurations/ozone-site/ozone.scm.ha.ratis.storage.dir', '' )
ozone_om_ratis_storage_dir = config['configurations']['ozone-site']['ozone.om.ratis.storage.dir']
ozone_om_ratis_snapshot_dir = config['configurations']['ozone-site']['ozone.om.ratis.snapshot.dir']

ozone_om_certs_dir = os.path.join(ozone_metadata_dirs,"/om/certs")
ozone_scm_certs_dir = os.path.join(ozone_metadata_dirs,"/scm/certs")

#core-site
core_site_configurations=config['configurations']['core-site']
core_site_attributes=config['configurationAttributes']['core-site']
if "core-site" not in config["configurations"] :
  core_site_configurations=config['configurations']['ozone-core-site']
  core_site_attributes=config['configurationAttributes']['ozone-core-site']
  
Logger.info(format("core_site_configurations: {core_site_configurations}"))

# check scm need to be inited 
def is_scm_needinit():
    if os.path.exists(ozone_scm_init_file):
        scm_version =  get_scm_version()
        Logger.info(scm_version)
        #after enabale kerberos,need init ca certs.
        if ozone_security_enabled and  not os.path.exists(ozone_scm_certs_dir) :
          return True 
        return False
    else :
        return True    
   
# check om need to be inited 
def is_om_needinit():
    if os.path.exists(ozone_om_init_file):
        om_version =  get_om_version()
        Logger.info(om_version)
        #after enabale kerberos,need init ca certs.
        if ozone_security_enabled and  not os.path.exists(ozone_om_certs_dir) :
          return True         
        return False  
    else :
        return True    


def is_scm_ha():
   try:
      Execute(format("ls {ozone_scm_ha_ratis_storage_dir} | wc -l  | grep -q ^0$"))
      Logger.info(format("current scm ha dir: {ozone_scm_ha_ratis_storage_dir} exists and contains content"))
      return False
   except Fail:    
      return True
 
# def is_om_ha():
#    try:
#       Execute(format("ls {ozone_om_ha_ratis_storage_dir} | wc -l  | grep -q ^0$"))
#       Logger.info(format("current om ha dir: {ozone_om_ha_ratis_storage_dir} exists and contains content"))
#       return False
#    except Fail:    
#       return True
 


# scm version file
def get_scm_version():
  if ozone_scm_init_file and os.path.isfile(ozone_scm_init_file):
      with open(ozone_scm_init_file) as f:
        file_content = f.read()
        return file_content
  else:
      return ""

# om version file
def get_om_version():
  if ozone_om_init_file and os.path.isfile(ozone_om_init_file):
      with open(ozone_om_init_file) as f:
        file_content = f.read()
        return file_content
  else:
      return ""



java_home = config['ambariLevelParams']['java_home']
java_version = expect("/ambariLevelParams/java_version", int)
java_exec = format("{java_home}/bin/java")



# get the correct version to use for checking stack features
version_for_stack_feature_checks = get_stack_feature_version(config)

stack_supports_ranger_kerberos = check_stack_feature(StackFeature.RANGER_KERBEROS_SUPPORT, version_for_stack_feature_checks)
stack_supports_ranger_audit_db = check_stack_feature(StackFeature.RANGER_AUDIT_DB_SUPPORT, version_for_stack_feature_checks)

ozone_om_httpaddress=config['configurations']['ozone-site']['ozone.om.http-address']

java64_home = config['ambariLevelParams']['java_home']
security_enabled = config['configurations']['cluster-env']['security_enabled']
ozone_security_enabled = config['configurations']['ozone-site']['ozone.security.enabled']
hadoop_security_authentication = config['configurations']['ozone-site']['hadoop.security.authentication'] #kerberos
if is_empty(hadoop_security_authentication) :
    hadoop_security_authentication = "simple" 
if security_enabled:
  _hostname_lowercase = config['agentLevelParams']['hostname'].lower()
  ozone_om_princ = config['configurations']['ozone-site']['ozone.om.kerberos.principal'].replace('_HOST',_hostname_lowercase)
  ozone_om_keytab_path = config['configurations']['ozone-site']['ozone.om.kerberos.keytab.file']

# ranger ozone plugin section start

# to get db connector jar
jdk_location = config['ambariLevelParams']['jdk_location']

# ranger host
ranger_admin_hosts = default("/clusterHostInfo/ranger_admin_hosts", [])
has_ranger_admin = not len(ranger_admin_hosts) == 0

# ranger support xml_configuration flag, instead of depending on ranger xml_configurations_supported/ranger-env introduced, using stack feature
xml_configurations_supported = check_stack_feature(StackFeature.RANGER_XML_CONFIGURATION, version_for_stack_feature_checks)

# ranger ozone plugin enabled property
enable_ranger_ozone = default("/configurations/ranger-ozone-plugin-properties/ranger-ozone-plugin-enabled", "No")
#Logger.info("/configurations/ranger-ozone-plugin-properties/ranger-ozone-plugin-enabled")
#Logger.info(enable_ranger_ozone)
enable_ranger_ozone = True if enable_ranger_ozone.lower() == 'yes' else False
#Logger.info(enable_ranger_ozone)

policymgr_mgr_url = config['configurations']['admin-properties']['policymgr_external_url']

# ranger ozone properties
if enable_ranger_ozone:
  # get ranger policy url
  policymgr_mgr_url = config['configurations']['admin-properties']['policymgr_external_url']
  Logger.info(policymgr_mgr_url)
  # can't get vaelue,temp enable it 
  #if xml_configurations_supported:
  #  policymgr_mgr_url = config['configurations']['ranger-ozone-security']['ranger.plugin.ozone.policy.rest.url']

  if not is_empty(policymgr_mgr_url) and policymgr_mgr_url.endswith('/'):
    policymgr_mgr_url = policymgr_mgr_url.rstrip('/')

  # ranger audit db user
  xa_audit_db_user = default('/configurations/admin-properties/audit_db_user', 'rangerlogger')

  # ranger ozone service/repository name
  repo_name = str(config['clusterName']) + '_ozone'
  repo_name_value = config['configurations']['ranger-ozone-security']['ranger.plugin.ozone.service.name']
  if not is_empty(repo_name_value) and repo_name_value != "{{repo_name}}":
    repo_name = repo_name_value

  common_name_for_certificate = config['configurations']['ranger-ozone-plugin-properties']['common.name.for.certificate']
  repo_config_username = config['configurations']['ranger-ozone-plugin-properties']['REPOSITORY_CONFIG_USERNAME']
  ranger_plugin_properties = config['configurations']['ranger-ozone-plugin-properties']
  policy_user = config['configurations']['ranger-ozone-plugin-properties']['policy_user']
  repo_config_password = config['configurations']['ranger-ozone-plugin-properties']['REPOSITORY_CONFIG_PASSWORD']

  # ranger-env config
  ranger_env = config['configurations']['ranger-env']

  # create ranger-env config having external ranger credential properties
  if not has_ranger_admin and enable_ranger_ozone:
    external_admin_username = default('/configurations/ranger-ozone-plugin-properties/external_admin_username', 'admin')
    external_admin_password = default('/configurations/ranger-ozone-plugin-properties/external_admin_password', 'admin')
    external_ranger_admin_username = default('/configurations/ranger-ozone-plugin-properties/external_ranger_admin_username', 'amb_ranger_admin')
    external_ranger_admin_password = default('/configurations/ranger-ozone-plugin-properties/external_ranger_admin_password', 'amb_ranger_admin')
    ranger_env = {}
    ranger_env['admin_username'] = external_admin_username
    ranger_env['admin_password'] = external_admin_password
    ranger_env['ranger_admin_username'] = external_ranger_admin_username
    ranger_env['ranger_admin_password'] = external_ranger_admin_password

  xa_audit_db_password = ''
  if not is_empty(config['configurations']['admin-properties']['audit_db_password']) and stack_supports_ranger_audit_db and has_ranger_admin:
    xa_audit_db_password = config['configurations']['admin-properties']['audit_db_password']

  downloaded_custom_connector = None
  previous_jdbc_jar_name = None
  driver_curl_source = None
  driver_curl_target = None
  previous_jdbc_jar = None

  if has_ranger_admin and stack_supports_ranger_audit_db:
    xa_audit_db_flavor = config['configurations']['admin-properties']['DB_FLAVOR']
    jdbc_jar_name, previous_jdbc_jar_name, audit_jdbc_url, jdbc_driver = get_audit_configs(config)

    downloaded_custom_connector = format("{exec_tmp_dir}/{jdbc_jar_name}") if stack_supports_ranger_audit_db else None
    driver_curl_source = format("{jdk_location}/{jdbc_jar_name}") if stack_supports_ranger_audit_db else None
    driver_curl_target = format("{stack_root}/current/{component_directory}/lib/{jdbc_jar_name}") if stack_supports_ranger_audit_db else None
    previous_jdbc_jar = format("{stack_root}/current/{component_directory}/lib/{previous_jdbc_jar_name}") if stack_supports_ranger_audit_db else None
    sql_connector_jar = ''

  

  ozone_ranger_plugin_config = {
    'username': repo_config_username,
    'password': repo_config_password,
    'ozone.om.http-address': ozone_om_httpaddress,
    'hadoop.security.authorization': security_enabled,
    'hadoop.security.authentication': hadoop_security_authentication,
   # 'ozone.security.authentication': ozone_security_authentication,
    'hadoop.security.auth_to_local': "",
  }


  if ozone_security_enabled :
    ozone_ranger_plugin_config['policy.download.auth.users'] = ozone_user
    ozone_ranger_plugin_config['tag.download.auth.users'] = ozone_user
    ozone_ranger_plugin_config['policy.grantrevoke.auth.users'] = ozone_user

  # there is something wrong when enable kerberos, infomation can't be updated,so init first
  ozone_ranger_plugin_config['policy.download.auth.users'] = ozone_user
  ozone_ranger_plugin_config['tag.download.auth.users'] = ozone_user
  ozone_ranger_plugin_config['policy.grantrevoke.auth.users'] = ozone_user

  #TODO: 
  #ozone_ranger_plugin_config['setup.additional.default.policies'] = "true"
  #ozone_ranger_plugin_config['default-policy.1.name'] = "Service Check User Policy for Ozone"
  #ozone_ranger_plugin_config['default-policy.1.resource.table'] = "ambarismoketest"
  #ozone_ranger_plugin_config['default-policy.1.resource.column-family'] = "*"
  #ozone_ranger_plugin_config['default-policy.1.resource.column'] = "*"
  #ozone_ranger_plugin_config['default-policy.1.policyItem.1.users'] = policy_user
  #ozone_ranger_plugin_config['default-policy.1.policyItem.1.accessTypes'] = "read,write,create"

  custom_ranger_service_config = generate_ranger_service_config(ranger_plugin_properties)
  if len(custom_ranger_service_config) > 0:
    ozone_ranger_plugin_config.update(custom_ranger_service_config)

  ozone_ranger_plugin_repo = {
    'isEnabled': 'true',
    'configs': ozone_ranger_plugin_config,
    'description': 'ozone repo',
    'name': repo_name,
    'type': 'ozone'
  }

  ranger_ozone_principal = None
  ranger_ozone_keytab = None
  if stack_supports_ranger_kerberos and security_enabled and 'ozone' in component_directory.lower():
    ranger_ozone_principal = ozone_om_princ
    ranger_ozone_keytab = ozone_om_keytab_path


  xa_audit_db_is_enabled = False
  if xml_configurations_supported and stack_supports_ranger_audit_db:
    xa_audit_db_is_enabled = config['configurations']['ranger-ozone-audit']['xasecure.audit.destination.db']

  xa_audit_hdfs_is_enabled = config['configurations']['ranger-ozone-audit']['xasecure.audit.destination.hdfs'] if xml_configurations_supported else False
  ssl_keystore_password = config['configurations']['ranger-ozone-policymgr-ssl']['xasecure.policymgr.clientssl.keystore.password'] if xml_configurations_supported else None
  ssl_truststore_password = config['configurations']['ranger-ozone-policymgr-ssl']['xasecure.policymgr.clientssl.truststore.password'] if xml_configurations_supported else None
  credential_file = format('/etc/ranger/{repo_name}/cred.jceks')

  # for SQLA explicitly disable audit to DB for Ranger
  if has_ranger_admin and stack_supports_ranger_audit_db and xa_audit_db_flavor.lower() == 'sqla':
    xa_audit_db_is_enabled = False

# need this to capture cluster name from where ranger ozone plugin is enabled
cluster_name = config['clusterName']

# ranger ozone plugin section end



ganglia_server_hosts = default('/clusterHostInfo/ganglia_server_host', []) # is not passed when ganglia is not present
has_ganglia_server = not len(ganglia_server_hosts) == 0
if has_ganglia_server:
  ganglia_server_host = ganglia_server_hosts[0]

set_instanceId = "false"
if 'cluster-env' in config['configurations'] and \
    'metrics_collector_external_hosts' in config['configurations']['cluster-env']:
  ams_collector_hosts = config['configurations']['cluster-env']['metrics_collector_external_hosts']
  set_instanceId = "true"
else:
  ams_collector_hosts = ",".join(default("/clusterHostInfo/metrics_collector_hosts", []))
has_metric_collector = not len(ams_collector_hosts) == 0
metric_collector_port = None
if has_metric_collector:
  if 'cluster-env' in config['configurations'] and \
      'metrics_collector_external_port' in config['configurations']['cluster-env']:
    metric_collector_port = config['configurations']['cluster-env']['metrics_collector_external_port']
  else:
    metric_collector_web_address = default("/configurations/ams-site/timeline.metrics.service.webapp.address", "0.0.0.0:6188")
    if metric_collector_web_address.find(':') != -1:
      metric_collector_port = metric_collector_web_address.split(':')[1]
    else:
      metric_collector_port = '6188'
  if default("/configurations/ams-site/timeline.metrics.service.http.policy", "HTTP_ONLY") == "HTTPS_ONLY":
    metric_collector_protocol = 'https'
  else:
    metric_collector_protocol = 'http'
  metric_truststore_path= default("/configurations/ams-ssl-client/ssl.client.truststore.location", "")
  metric_truststore_type= default("/configurations/ams-ssl-client/ssl.client.truststore.type", "")
  metric_truststore_password= default("/configurations/ams-ssl-client/ssl.client.truststore.password", "")
  pass
metrics_report_interval = default("/configurations/ams-site/timeline.metrics.sink.report.interval", 60)
metrics_collection_period = default("/configurations/ams-site/timeline.metrics.sink.collection.period", 10)

host_in_memory_aggregation = default("/configurations/ams-site/timeline.metrics.host.inmemory.aggregation", True)
host_in_memory_aggregation_port = default("/configurations/ams-site/timeline.metrics.host.inmemory.aggregation.port", 61888)
is_aggregation_https_enabled = False
if default("/configurations/ams-site/timeline.metrics.host.inmemory.aggregation.http.policy", "HTTP_ONLY") == "HTTPS_ONLY":
  host_in_memory_aggregation_protocol = 'https'
  is_aggregation_https_enabled = True
else:
  host_in_memory_aggregation_protocol = 'http'


# node hostname
hostname = config['agentLevelParams']['hostname']


# zookeeper for hadoop metrics
zookeeper_hosts = config['clusterHostInfo']['zookeeper_server_hosts']
zookeeper_port = default('/configurations/zoo.cfg/clientPort', None)

# get comma separated lists of zookeeper hosts from clusterHostInfo
index = 0
zookeeper_quorum = ""
for host in zookeeper_hosts:
  zookeeper_host = host
  if zookeeper_port is not None:
    zookeeper_host = host + ":" + str(zookeeper_port)

  zookeeper_quorum += zookeeper_host
  index += 1
  if index < len(zookeeper_hosts):
    zookeeper_quorum += ","


    