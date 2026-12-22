#!/usr/bin/python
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

import socket
import status_params
import os
from urlparse import urlparse

from ambari_commons.constants import AMBARI_SUDO_BINARY
from resource_management import *
from resource_management.libraries.functions.stack_features import check_stack_feature
from resource_management.libraries.functions.constants import StackFeature
from resource_management.libraries.functions import conf_select, stack_select
from resource_management.libraries.functions.version import format_stack_version, get_major_version
from resource_management.libraries.functions.copy_tarball import get_sysprep_skip_copy_tarballs_hdfs
from resource_management.libraries.functions.format import format
from resource_management.libraries.functions.default import default
from resource_management.libraries.functions import get_kinit_path
from resource_management.libraries.functions.get_not_managed_resources import get_not_managed_resources
from resource_management.libraries.resources.hdfs_resource import HdfsResource
from resource_management.libraries.script.script import Script
from ambari_commons.constants import AMBARI_SUDO_BINARY
from resource_management.libraries.functions.copy_tarball import get_current_version
from resource_management.libraries.functions.stack_features import check_stack_feature, get_stack_feature_version
from resource_management.libraries.functions import StackFeature

sudo = AMBARI_SUDO_BINARY

# a map of the Ambari role to the component name
# for use with <stack-root>/current/<component>
SERVER_ROLE_DIRECTORY_MAP = {
  'SPARK3_JOBHISTORYSERVER' : 'spark3-historyserver',
  'SPARK3_CLIENT' : 'spark3-client',
  'SPARK3_THRIFTSERVER' : 'spark3-thriftserver'

}

HIVE_SERVER_ROLE_DIRECTORY_MAP = {
  'HIVE_METASTORE' : 'hive-metastore',
  'HIVE_SERVER' : 'hive-server2',
  'HIVE_CLIENT' : 'hive-client',
  'HIVE_SERVER_INTERACTIVE' : 'hive-server2'
}

component_directory = Script.get_component_from_role(SERVER_ROLE_DIRECTORY_MAP, "SPARK3_CLIENT")
hive_component_directory = Script.get_component_from_role(HIVE_SERVER_ROLE_DIRECTORY_MAP, "HIVE_CLIENT")

config = Script.get_config()
tmp_dir = Script.get_tmp_dir()
sudo = AMBARI_SUDO_BINARY
fqdn = socket.getfqdn().lower()

retryAble = default("/commandParams/command_retry_enabled", False)

cluster_name = config['clusterName']
stack_name = status_params.stack_name
stack_root = Script.get_stack_root()
#3.2
stack_version_unformatted = config['clusterLevelParams']['stack_version']
#3.2.0.0
stack_version_formatted = format_stack_version(stack_version_unformatted)
#3.2
major_stack_version = get_major_version(stack_version_formatted)

#3.2.1.0-001
effective_version = get_current_version(service="SPARK3")

sysprep_skip_copy_tarballs_hdfs = get_sysprep_skip_copy_tarballs_hdfs()

# New Cluster Stack Version that is defined during the RESTART of a Stack Upgrade
version = default("/commandParams/version", None)

spark_conf = '/etc/spark3/conf'
hadoop_conf_dir = conf_select.get_hadoop_conf_dir()
hadoop_bin_dir = stack_select.get_hadoop_dir("bin")

if stack_version_formatted and check_stack_feature(StackFeature.ROLLING_UPGRADE, stack_version_formatted):
  hadoop_home = stack_select.get_hadoop_dir("home")
  spark_conf = format("{stack_root}/current/{component_directory}/conf")
  spark_log_dir = config['configurations']['spark3-env']['spark_log_dir']
  spark_pid_dir = status_params.spark_pid_dir  
  spark_home = format("{stack_root}/current/{component_directory}")


spark_daemon_memory = config['configurations']['spark3-env']['spark_daemon_memory']
spark_thrift_server_conf_file = spark_conf + "/spark-thrift-sparkconf.conf"
java_home = config['ambariLevelParams']['java_home']

hdfs_user = config['configurations']['hadoop-env']['hdfs_user']
hdfs_principal_name = config['configurations']['hadoop-env']['hdfs_principal_name']
hdfs_user_keytab = config['configurations']['hadoop-env']['hdfs_user_keytab']
user_group = config['configurations']['cluster-env']['user_group']

spark_user = status_params.spark_user
hive_user = status_params.hive_user
spark_group = status_params.spark_group
user_group = status_params.user_group
spark_hdfs_user_dir = format("/user/{spark_user}")
spark_history_dir = default('/configurations/spark3-defaults/spark.history.fs.logDirectory', "hdfs:///spark3-history")

spark3_lib_dir = "/var/lib/spark3"
spark_history_store_path = default("/configurations/spark3-defaults/spark.history.store.path", "/var/lib/spark3/shs_db")

spark_warehouse_dir = config['configurations']['spark3-defaults']["spark.sql.warehouse.dir"]
whs_dir_protocol = urlparse(spark_warehouse_dir).scheme
default_metastore_catalog = config['configurations']['spark3-hive-site-override']["metastore.catalog.default"]

spark_history_server_pid_file = status_params.spark_history_server_pid_file
spark_thrift_server_pid_file = status_params.spark_thrift_server_pid_file

spark_history_server_start = format("{spark_home}/sbin/start-history-server.sh")
spark_history_server_stop = format("{spark_home}/sbin/stop-history-server.sh")

spark_thrift_server_start = format("{spark_home}/sbin/start-thriftserver.sh")
spark_thrift_server_stop = format("{spark_home}/sbin/stop-thriftserver.sh")
spark_hadoop_lib_native = format("{stack_root}/current/hadoop-client/lib/native:{stack_root}/current/hadoop-client/lib/native/Linux-amd64-64")

run_example_cmd = format("{spark_home}/bin/run-example")
spark_smoke_example = "SparkPi"
spark_service_check_cmd = format(
  "{run_example_cmd} --master yarn --deploy-mode cluster --num-executors 1 --driver-memory 256m --executor-memory 256m --executor-cores 1 {spark_smoke_example} 1")

spark_jobhistoryserver_hosts = default("/clusterHostInfo/spark3_jobhistoryserver_hosts", [])

if len(spark_jobhistoryserver_hosts) > 0:
  spark_history_server_host = spark_jobhistoryserver_hosts[0]
else:
  spark_history_server_host = "localhost"

# spark-defaults params
ui_ssl_enabled = default("configurations/spark3-defaults/spark.ssl.enabled", False)

spark_yarn_historyServer_address = default(spark_history_server_host, "localhost")
spark_history_scheme = "http"
spark_history_ui_port = config['configurations']['spark3-defaults']['spark.history.ui.port']

if ui_ssl_enabled:
  spark_history_ui_port = str(int(spark_history_ui_port) + 400)
  spark_history_scheme = "https"


spark_env_sh = config['configurations']['spark3-env']['content']
spark_log4j_properties = config['configurations']['spark3-log4j-properties']['content']
spark_metrics_properties = config['configurations']['spark3-metrics-properties']['content']

hive_server_host = default("/clusterHostInfo/hive_server_hosts", [])
is_hive_installed = not len(hive_server_host) == 0
security_enabled = config['configurations']['cluster-env']['security_enabled']

sac_enabled = default("configurations/spark3-atlas-application-properties-override/atlas.spark.enabled", False)
if type(sac_enabled) is str:
  sac_enabled = str(sac_enabled).upper() == 'TRUE'

if sac_enabled:
  atlas_application_properties_to_include = ["atlas.cluster.name", "atlas.kafka.bootstrap.servers", "atlas.kafka.security.protocol",
                                            "atlas.rest.address", "atlas.authentication.method.kerberos.principal", "atlas.authentication.method.kerberos",
                                            "atlas.authentication.method.kerberos.keytab"]
  application_properties = dict(config['configurations']['application-properties'])
  spark_atlas_jar_dir = "/usr/hdp/current/spark-atlas-connector/"
  if security_enabled:
    atlas_kafka_keytab = default("/configurations/spark3-atlas-application-properties-override/atlas.jaas.KafkaClient.option.keyTab", None)
    kafka_user = config['configurations']['kafka-env']['kafka_user']
    secure_atlas_application_properties_to_include = {"atlas.jaas.KafkaClient.loginModuleControlFlag":"required", "atlas.jaas.KafkaClient.loginModuleName":"com.sun.security.auth.module.Krb5LoginModule",
                                                      "atlas.jaas.KafkaClient.option.serviceName":"{{kafka_user}}", "atlas.jaas.KafkaClient.option.storeKey":"true",
                                                      "atlas.jaas.KafkaClient.option.useKeyTab":"true"}

application_properties_override = dict(default("/configurations/spark3-atlas-application-properties-override", []))
application_properties_yarn = dict(default("/configurations/spark3-atlas-application-properties-yarn", []))
atlas_properties_path = spark_conf + os.sep + "atlas-application.properties"
atlas_properties_for_yarn_path = spark_conf + os.sep + "atlas-application.properties.yarn"


kinit_path_local = get_kinit_path(default('/configurations/kerberos-env/executable_search_paths', None))
spark_kerberos_keytab =  config['configurations']['spark3-defaults']['spark.history.kerberos.keytab']
spark_kerberos_principal =  config['configurations']['spark3-defaults']['spark.history.kerberos.principal']
smoke_user = config['configurations']['cluster-env']['smokeuser']
smoke_user_keytab = config['configurations']['cluster-env']['smokeuser_keytab']
smokeuser_principal =  config['configurations']['cluster-env']['smokeuser_principal_name']

spark_thriftserver_hosts = default("/clusterHostInfo/spark3_thriftserver_hosts", [])
has_spark_thriftserver = not len(spark_thriftserver_hosts) == 0

# hive-site params
spark_hive_properties = {
  'hive.metastore.uris': default('/configurations/hive-site/hive.metastore.uris', '')
}

# security settings
if security_enabled:
  spnego_principal = config['configurations']['spark3-defaults']['history.server.spnego.kerberos.principal']
  spnego_principal = spnego_principal.replace('_HOST', fqdn)
  spnego_keytab = config['configurations']['spark3-defaults']['history.server.spnego.keytab.file']

  spark_principal = spark_kerberos_principal.replace('_HOST', fqdn)

  if is_hive_installed:
    spark_hive_properties.update({
      'hive.metastore.sasl.enabled': str(config['configurations']['hive-site']['hive.metastore.sasl.enabled']).lower(),
      'hive.metastore.kerberos.keytab.file': config['configurations']['hive-site']['hive.metastore.kerberos.keytab.file'],
      'hive.server2.authentication.spnego.principal': config['configurations']['hive-site']['hive.server2.authentication.spnego.principal'],
      'hive.server2.authentication.spnego.keytab': config['configurations']['hive-site']['hive.server2.authentication.spnego.keytab'],
      'hive.metastore.kerberos.principal': config['configurations']['hive-site']['hive.metastore.kerberos.principal'],
      'hive.server2.authentication.kerberos.principal': config['configurations']['hive-site']['hive.server2.authentication.kerberos.principal'],
      'hive.server2.authentication.kerberos.keytab': config['configurations']['hive-site']['hive.server2.authentication.kerberos.keytab'],
      'hive.server2.authentication': config['configurations']['hive-site']['hive.server2.authentication'],
    })

    hive_kerberos_keytab = config['configurations']['spark3-hive-site-override']['hive.server2.authentication.kerberos.keytab']
    default_hive_kerberos_principal = config['configurations']['spark3-hive-site-override']['hive.server2.authentication.kerberos.principal']
    hive_kerberos_principal = default_hive_kerberos_principal.replace('_HOST', fqdn)

spark_transport_mode = config['configurations']['spark3-hive-site-override']['hive.server2.transport.mode']

if spark_transport_mode.lower() == 'binary':
  spark_thrift_port = int(config['configurations']['spark3-hive-site-override']['hive.server2.thrift.port'])
elif spark_transport_mode.lower() == 'http':
  spark_thrift_port = int(config['configurations']['spark3-hive-site-override']['hive.server2.thrift.http.port'])
  spark_thrift_ssl_enabled = default("configurations/spark3-hive-site-override/hive.server2.use.SSL", False)
  spark_thrift_endpoint = default("configurations/spark3-hive-site-override/hive.server2.http.endpoint", "cliservice")

# thrift server support - available on HDP 2.3 or higher
spark_thrift_sparkconf = None
spark_thrift_cmd_opts_properties = ''
spark_thrift_fairscheduler_content = None
spark_thrift_master = "yarn-client"
if 'nm_hosts' in config['clusterHostInfo'] and len(config['clusterHostInfo']['nodemanager_hosts']) == 1:
  # use local mode when there's only one nodemanager
  spark_thrift_master = "local[4]"

if has_spark_thriftserver and 'spark3-thrift-sparkconf' in config['configurations']:
  spark_thrift_sparkconf = config['configurations']['spark3-thrift-sparkconf']
  spark_thrift_cmd_opts_properties = config['configurations']['spark3-env']['spark_thrift_cmd_opts']

  if 'spark3-thrift-fairscheduler' in config['configurations'] and 'fairscheduler_content' in config['configurations']['spark3-thrift-fairscheduler']:
    spark_thrift_fairscheduler_content = config['configurations']['spark3-thrift-fairscheduler']['fairscheduler_content']

if is_hive_installed:
  # update default metastore client properties (async wait for metastore component) it is useful in case of
  # blueprint provisioning when hive-metastore and spark-thriftserver is not on the same host.
  spark_hive_properties.update({
    'hive.metastore.client.socket.timeout' : config['configurations']['hive-site']['hive.metastore.client.socket.timeout']
  })

  spark3_hive_site_override_properties = config['configurations']['spark3-hive-site-override'].copy()
  if not default_metastore_catalog:
    spark3_hive_site_override_properties.pop("metastore.catalog.default")
  spark_hive_properties.update(spark3_hive_site_override_properties)

default_fs = config['configurations']['core-site']['fs.defaultFS']
hdfs_site = config['configurations']['hdfs-site']
hdfs_resource_ignore_file = "/var/lib/ambari-agent/data/.hdfs_resource_ignore"

hive_schematool_bin = format('{stack_root}/current/{hive_component_directory}/bin')
hive_metastore_db_type = config['configurations']['hive-env']['hive_database_type']

ats_host = set(default("/clusterHostInfo/app_timeline_server_hosts", []))
has_ats = len(ats_host) > 0

dfs_type = default("/clusterLevelParams/dfs_type", "")
 

import functools
#create partial functions with common arguments for every HdfsResource call
#to create/delete hdfs directory/file/copyfromlocal we need to call params.HdfsResource in code
HdfsResource = functools.partial(
  HdfsResource,
  user=hdfs_user,
  hdfs_resource_ignore_file = hdfs_resource_ignore_file,
  security_enabled = security_enabled,
  keytab = hdfs_user_keytab,
  kinit_path_local = kinit_path_local,
  hadoop_bin_dir = hadoop_bin_dir,
  hadoop_conf_dir = hadoop_conf_dir,
  principal_name = hdfs_principal_name,
  hdfs_site = hdfs_site,
  default_fs = default_fs,
  immutable_paths = get_not_managed_resources(),
  dfs_type = dfs_type
)

#shuffer config
spark_aux_conf = '/etc/spark3/conf/aux'

# get the correct version to use for checking stack features
version_for_stack_feature_checks = get_stack_feature_version(config)

stack_supports_ranger_kerberos = check_stack_feature(StackFeature.RANGER_KERBEROS_SUPPORT, version_for_stack_feature_checks)
stack_supports_ranger_audit_db = check_stack_feature(StackFeature.RANGER_AUDIT_DB_SUPPORT, version_for_stack_feature_checks)



# ranger spark3 plugin section start

# to get db connector jar
jdk_location = config['ambariLevelParams']['jdk_location']

# ranger host
ranger_admin_hosts = default("/clusterHostInfo/ranger_admin_hosts", [])
has_ranger_admin = not len(ranger_admin_hosts) == 0

# ranger support xml_configuration flag, instead of depending on ranger xml_configurations_supported/ranger-env introduced, using stack feature
xml_configurations_supported = check_stack_feature(StackFeature.RANGER_XML_CONFIGURATION, version_for_stack_feature_checks)

# ranger spark3 plugin enabled property
enable_ranger_spark3 = default("/configurations/ranger-spark3-plugin-properties/ranger-spark3-plugin-enabled", "No")
#Logger.info("/configurations/ranger-spark3-plugin-properties/ranger-spark3-plugin-enabled")
#Logger.info(enable_ranger_spark3)
enable_ranger_spark3 = True if enable_ranger_spark3.lower() == 'yes' else False
#Logger.info(enable_ranger_spark3)

policymgr_mgr_url = config['configurations']['admin-properties']['policymgr_external_url']

# ranger spark3 properties
if enable_ranger_spark3:
  # get ranger policy url
  policymgr_mgr_url = config['configurations']['admin-properties']['policymgr_external_url']
  Logger.info(policymgr_mgr_url)
  # can't get vaelue,temp enable it 
  #if xml_configurations_supported:
  #  policymgr_mgr_url = config['configurations']['ranger-spark3-security']['ranger.plugin.spark3.policy.rest.url']

  if not is_empty(policymgr_mgr_url) and policymgr_mgr_url.endswith('/'):
    policymgr_mgr_url = policymgr_mgr_url.rstrip('/')

  # ranger audit db user
  xa_audit_db_user = default('/configurations/admin-properties/audit_db_user', 'rangerlogger')

  ranger_spark_ssl_config_file = os.path.join("/etc/spark3/conf","ranger-policymgr-ssl.xml")

  # ranger spark3 service/repository name
  hive_repo_name = str(config['clusterName']) + '_hive'
  repo_name = str(config['clusterName']) + '_spark3'
  repo_name_value = config['configurations']['ranger-spark3-security']['ranger.plugin.spark3.service.name']
  if not is_empty(repo_name_value) and repo_name_value != "{{repo_name}}":
    repo_name = repo_name_value

  common_name_for_certificate = config['configurations']['ranger-spark3-plugin-properties']['common.name.for.certificate']
  repo_config_username = config['configurations']['ranger-spark3-plugin-properties']['REPOSITORY_CONFIG_USERNAME']
  ranger_plugin_properties = config['configurations']['ranger-spark3-plugin-properties']
  policy_user = config['configurations']['ranger-spark3-plugin-properties']['policy_user']
  repo_config_password = config['configurations']['ranger-spark3-plugin-properties']['REPOSITORY_CONFIG_PASSWORD']

  # ranger-env config
  ranger_env = config['configurations']['ranger-env']

  # create ranger-env config having external ranger credential properties
  if not has_ranger_admin and enable_ranger_spark3:
    external_admin_username = default('/configurations/ranger-spark3-plugin-properties/external_admin_username', 'admin')
    external_admin_password = default('/configurations/ranger-spark3-plugin-properties/external_admin_password', 'admin')
    external_ranger_admin_username = default('/configurations/ranger-spark3-plugin-properties/external_ranger_admin_username', 'amb_ranger_admin')
    external_ranger_admin_password = default('/configurations/ranger-spark3-plugin-properties/external_ranger_admin_password', 'amb_ranger_admin')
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


  xa_audit_db_is_enabled = False
  if xml_configurations_supported and stack_supports_ranger_audit_db:
    xa_audit_db_is_enabled = config['configurations']['ranger-spark3-audit']['xasecure.audit.destination.db']

  xa_audit_hdfs_is_enabled = config['configurations']['ranger-spark3-audit']['xasecure.audit.destination.hdfs'] if xml_configurations_supported else False
  ssl_keystore_password = config['configurations']['ranger-spark3-policymgr-ssl']['xasecure.policymgr.clientssl.keystore.password'] if xml_configurations_supported else None
  ssl_truststore_password = config['configurations']['ranger-spark3-policymgr-ssl']['xasecure.policymgr.clientssl.truststore.password'] if xml_configurations_supported else None
  credential_file = format('/etc/ranger/{repo_name}/cred.jceks')

  # for SQLA explicitly disable audit to DB for Ranger
  if has_ranger_admin and stack_supports_ranger_audit_db and xa_audit_db_flavor.lower() == 'sqla':
    xa_audit_db_is_enabled = False

  # need this to capture cluster name from where ranger spark3 plugin is enabled
  cluster_name = config['clusterName']

  # ranger spark3 plugin enabled property
  ranger_plugin_spark_policy_cachedir = format(default("/configurations/ranger-spark3-plugin-properties/ranger.plugin.spark.policy.cache.dir","/etc/ranger/{repo_name}/policycache"))
  xasecure_audit_destination_hdfs_batch_filespool_dir = format(default("xasecure.audit.destination.hdfs.batch.filespool.dir","/var/log/spark3/audit/hdfs/spool"))
  xasecure_audit_destination_solr_batch_filespool_dir = format(default("xasecure.audit.destination.solr.batch.filespool.dir","/var/log/spark3/audit/solr/spool")) 
  # ranger spark3 plugin section end

#iceberg used
hive_metastore_uris = default('/configurations/hive-site/hive.metastore.uris', '')
hive_metastore_warehouse_dir = default('/configurations/hive-site/hive.metastore.warehouse.dir', '')

# configurations of HDFS
namenode_hosts = default("/clusterHostInfo/namenode_hosts", [])
namenode_hosts.sort()
namenode_address = None
if 'dfs.namenode.rpc-address' in config['configurations']['hdfs-site']:
  namenode_rpcaddress = config['configurations']['hdfs-site']['dfs.namenode.rpc-address']
  # namenode_address = format("hdfs://{namenode_rpcaddress}")
  namenode_address = namenode_rpcaddress
else:
  namenode_address = config['configurations']['core-site']['fs.defaultFS']
# To judge whether the namenode HA mode
logical_name = ''
dfs_ha_enabled = False
dfs_ha_nameservices = default("/configurations/hdfs-site/dfs.nameservices", None)
dfs_ha_namenode_ids = default(format("/configurations/hdfs-site/dfs.ha.namenodes.{dfs_ha_nameservices}"), None)
dfs_ha_namemodes_ids_list = []
if dfs_ha_namenode_ids:
  dfs_ha_namemodes_ids_list = dfs_ha_namenode_ids.split(",")
  dfs_ha_namenode_ids_array_len = len(dfs_ha_namemodes_ids_list)
  if dfs_ha_namenode_ids_array_len > 1:
    dfs_ha_enabled = True
if dfs_ha_enabled:
  # namenode_address = format('hdfs://{dfs_ha_nameservices}') 
  namenode_address = dfs_ha_nameservices  

hive_metastore_warehouse_dir_hdfs =  format('hdfs://{namenode_address}/{hive_metastore_warehouse_dir}')


# graphite_exporter
prometheus_graphite_exporter_host=""
prometheus_graphite_exporter_port="9109"
if "prometheus_graphite_exporter_hosts" in config['clusterHostInfo']:
  prometheus_graphite_exporter_hosts = config['clusterHostInfo']['prometheus_graphite_exporter_hosts']
  prometheus_graphite_exporter_port = default('/configurations/graphite_exporter_mapping/graphite.listen.port', None)
  # get comma separated lists of doris fe hosts from clusterHostInfo
  for host in prometheus_graphite_exporter_hosts:
    prometheus_graphite_exporter_host = host


