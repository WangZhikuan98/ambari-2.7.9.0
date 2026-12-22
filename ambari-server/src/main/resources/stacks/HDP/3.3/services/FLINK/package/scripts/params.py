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

sudo = AMBARI_SUDO_BINARY

# a map of the Ambari role to the component name
# for use with <stack-root>/current/<component>
SERVER_ROLE_DIRECTORY_MAP = {
  'FLINK_JOBHISTORYSERVER' : 'flink-historyserver',
  'FLINK_CLIENT' : 'flink-client'
}


component_directory = Script.get_component_from_role(SERVER_ROLE_DIRECTORY_MAP, "FLINK_CLIENT")

config = Script.get_config()
tmp_dir = Script.get_tmp_dir()
sudo = AMBARI_SUDO_BINARY
fqdn = socket.getfqdn().lower()

cluster_name = config['clusterName']
stack_name = status_params.stack_name
stack_root = Script.get_stack_root()
#3.2
stack_version_unformatted = config['clusterLevelParams']['stack_version']
#3.2.0.0
stack_version_formatted = format_stack_version(stack_version_unformatted)
#3.2
major_stack_version = get_major_version(stack_version_formatted)

#3.2.1.0-001,firsttime sometime is 3.2 //TODO
effective_version = get_current_version(service="FLINK")

sysprep_skip_copy_tarballs_hdfs = get_sysprep_skip_copy_tarballs_hdfs()

# New Cluster Stack Version that is defined during the RESTART of a Stack Upgrade
version = default("/commandParams/version", None)

flink_conf = '/etc/flink/conf'
hadoop_conf_dir = conf_select.get_hadoop_conf_dir()
hadoop_bin_dir = stack_select.get_hadoop_dir("bin")

if stack_version_formatted and check_stack_feature(StackFeature.ROLLING_UPGRADE, stack_version_formatted):
  hadoop_home = stack_select.get_hadoop_dir("home")
  flink_conf = format("{stack_root}/current/{component_directory}/conf")
  flink_log_dir = config['configurations']['flink-conf']['flink_log_dir']
  flink_pid_dir = status_params.flink_pid_dir
  flink_home = format("{stack_root}/current/{component_directory}")

flink_daemon_memory = config['configurations']['flink-conf']['flink_daemon_memory']
java_home = config['ambariLevelParams']['java_home']

hdfs_user = config['configurations']['hadoop-env']['hdfs_user']
hdfs_principal_name = config['configurations']['hadoop-env']['hdfs_principal_name']
hdfs_user_keytab = config['configurations']['hadoop-env']['hdfs_user_keytab']
user_group = config['configurations']['cluster-env']['user_group']

flink_user = status_params.flink_user
flink_group = status_params.flink_group
user_group = status_params.user_group
flink_hdfs_user_dir = format("/user/{flink_user}")
flink_archive_history_dir = default('/configurations/flink-conf/historyserver.archive.fs.dir', "hdfs:///flink-archive/history/")
flink_archive_jobmanager_dir = default('/configurations/flink-conf/jobmanager.archive.fs.dir', "hdfs:///flink-archive/jobmanager/")

flink_lib_dir = "/var/lib/flink"
flink_history_store_path = default("/configurations/flink-conf/flink.history.store.path", "/var/lib/flink/fhs_db")

flink_history_server_pid_file = status_params.flink_history_server_pid_file
 
flink_history_server_start = format("{flink_home}/bin/historyserver.sh start")
flink_history_server_stop = format("{flink_home}/bin/historyserver.sh stop")

flink_hadoop_lib_native = format("{stack_root}/current/hadoop-client/lib/native:{stack_root}/current/hadoop-client/lib/native/Linux-amd64-64")


# TODO: WordCount
run_example_cmd = format("{flink_home}/bin/run-example")
flink_smoke_example = "SparkPi"
flink_service_check_cmd = format(
  "{run_example_cmd} --master yarn --deploy-mode cluster --num-executors 1 --driver-memory 256m --executor-memory 256m --executor-cores 1 {flink_smoke_example} 1")

flink_jobhistoryserver_hosts = default("/clusterHostInfo/flink_jobhistoryserver_hosts", [])

if len(flink_jobhistoryserver_hosts) > 0:
  flink_history_server_host = flink_jobhistoryserver_hosts[0]
else:
  flink_history_server_host = "localhost"




# flink_conf params
ui_ssl_enabled = default("configurations/flink-conf/historyserver.web.ssl.enabled", False)

flink_yarn_historyServer_address = default(flink_history_server_host, "localhost")
flink_history_scheme = "http"
flink_history_ui_port = config['configurations']['flink-conf']['historyserver.web.port']

flink_historyServer_address = format("{flink_history_server_host}:{flink_history_ui_port}")

if ui_ssl_enabled:
  flink_history_ui_port = str(int(flink_history_ui_port) + 400)
  flink_history_scheme = "https"


flink_conf_yaml = config['configurations']['flink-conf']['content']
flink_log4j_properties = config['configurations']['flink-log4j-properties']['content']
flink_log4j_cli_properties = config['configurations']['flink-log4j-cli-properties']['content']
flink_log4j_console_properties = config['configurations']['flink-log4j-console-properties']['content']
flink_log4j_session_properties = config['configurations']['flink-log4j-session-properties']['content']
flink_logback_xml = config['configurations']['flink-logback']['content']
flink_logback_console_xml = config['configurations']['flink-logback-console']['content']
flink_logback_session_xml = config['configurations']['flink-logback-session']['content']
 

hive_server_host = default("/clusterHostInfo/hive_server_hosts", [])
is_hive_installed = not len(hive_server_host) == 0
security_enabled = config['configurations']['cluster-env']['security_enabled']


kinit_path_local = get_kinit_path(default('/configurations/kerberos-env/executable_search_paths', None))
flink_kerberos_keytab =  config['configurations']['flink-conf']['security.kerberos.login.keytab']
flink_kerberos_principal =  config['configurations']['flink-conf']['security.kerberos.login.principal']
smoke_user = config['configurations']['cluster-env']['smokeuser']
smoke_user_keytab = config['configurations']['cluster-env']['smokeuser_keytab']
smokeuser_principal =  config['configurations']['cluster-env']['smokeuser_principal_name']


# hive-site params
flink_hive_properties = {
  'hive.metastore.uris': default('/configurations/hive-site/hive.metastore.uris', '')
}

# security settings
if security_enabled:
  spnego_principal = config['configurations']['flink-conf']['security.kerberos.login.principal']
  spnego_principal = spnego_principal.replace('_HOST', fqdn)
  spnego_keytab = config['configurations']['flink-conf']['security.kerberos.login.keytab']

  flink_principal = flink_kerberos_principal.replace('_HOST', fqdn)


default_fs = config['configurations']['core-site']['fs.defaultFS']
hdfs_site = config['configurations']['hdfs-site']
hdfs_resource_ignore_file = "/var/lib/ambari-agent/data/.hdfs_resource_ignore"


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

default_fs = config['configurations']['core-site']['fs.defaultFS']

#{{default_fs}}/{{stack_name.lower()}}/apps/{{version}}/flink/
yarn_provided_lib_dirs = config['configurations']['flink-conf']['yarn.provided.lib.dirs']


#flink catalog used in test_init.sql.j2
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
