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
import os
from resource_management.libraries.functions import format
from resource_management.libraries.script.script import Script
from resource_management.libraries.functions.version import format_stack_version
from resource_management.libraries.functions.default import default
from resource_management.libraries.functions.get_stack_version import get_stack_version
from resource_management.libraries.functions.is_empty import is_empty
from resource_management.libraries.functions import stack_select
from resource_management.libraries.functions import conf_select
from resource_management.libraries.functions.get_not_managed_resources import get_not_managed_resources
from resource_management.core.logger import Logger

# server configurations
config = Script.get_config()
stack_root = Script.get_stack_root()
stack_name = default("/clusterLevelParams/stack_name", None)

stack_version_unformatted = config['serviceLevelParams']['version']
stack_version_formatted = format_stack_version(stack_version_unformatted)

print ("------------------------------------")
print ("server configuratioins : %s %s" % (stack_root, stack_name))

# Version being upgraded/downgraded to
version = default("/commandParams/version", stack_version_formatted)

hostname = config['agentLevelParams']['hostname']

print ("hostname : %s %s" % (hostname, version))   # hostname : master 3.0.0.0-512
print ("------------------------------------")

stack_version = config['repositoryFile']['repoVersion']
java_home = config['ambariLevelParams']['java_home']

env_vars = {
    'JAVA_HOME':java_home,
    'PATH':java_home+'/bin:'+os.environ['PATH'],
    'LANG':'en_US.UTF-8',
    'JAVA_TOOL_OPTIONS': '-Dfile.encoding=UTF-8'
}


service_user = config['configurations']['utools-env']['service.username']
service_group = config['configurations']['utools-env']['service.group']
utools_rootdir = config['configurations']['utools-env']['utools_rootdir']


#Fsimage params
# default clickhouse parameters
fsimage_service_dir = config['configurations']['fsimage-env']['fsimage_service_dir']
fsimage_pid_dir = config['configurations']['fsimage-env']['fsimage_pid_dir']
fsimage_pid_file=format("{fsimage_pid_dir}/fsimage.pid")


#Params
bdp_hadoop_filesystem_image_dir=config["configurations"]["hdfs-site"]["dfs.namenode.name.dir"]
wds_bdp_pplus_name = config['configurations']['fsimage-env']['wds.bdp.pplus.name'].upper()
bdp_hive_tenant_map_url = config['configurations']['fsimage-env']['bdp.hive.tenant.map.url']
url_port=config['configurations']['fsimage-env']['url.port']
header_token=config['configurations']['fsimage-env']['bdp.hive.tenant.map.header.token']
header_system_name=config['configurations']['fsimage-env']['bdp.hive.tenant.map.header.system.name']

bdp_hadoop_nn_status_url=config['configurations']['fsimage-env']['bdp.hadoop.nn.status.url']

#kerberos or not
security_enabled  = config['configurations']['cluster-env']['security_enabled']
Logger.info("security_enabled: {0}".format(security_enabled))

if security_enabled:
  kerberos_krb5_conf = config["configurations"]["krb5-conf"]["content"]
  kafka_security_keytab = config["configurations"]["fsimage-env"]["kafka.security.keytab"]
  kafka_security_principal = config['configurations']['fsimage-env']['kafka.security.principal']

  
#file
fsimage_application_properties=config['configurations']['fsimage-env']['application.properties']


#clusterHostInfo
clickhouse_server_hosts = config["clusterHostInfo"]["clickhouse_server_hosts"][0]

#hive.dir
hive_metastore_warehouse_dir= config["configurations"]["hive-site"]["hive.metastore.warehouse.dir"]
hive_metastore_warehouse_external_dir= config["configurations"]["hive-site"]["hive.metastore.warehouse.external.dir"]

clusterName = config["clusterLevelParams"]["cluster_name"]
Logger.info("clusterName: {0}".format(clusterName))

kafka_brokers_list = []
kafka_broker_hosts = config['clusterHostInfo']['kafka_broker_hosts']
kafka_broker_port = default('/configurations/kafka-broker/port','6667')
for host in kafka_broker_hosts:
  kafka_broker_host_port = host
  if kafka_broker_port is not None:
    kafka_broker_host_port = host + ":" + str(kafka_broker_port)
  kafka_brokers_list.append(kafka_broker_host_port)

kafka_brokers_string = ','.join(kafka_brokers_list)

Logger.info("kafka_brokers: {0}".format(kafka_brokers_string))


#HDFS2S3 params

#path
hadoop_conf_dir=format("{stack_root}/{version}/hadoop/conf")
Logger.info("hadoop_conf_dir: {0}".format(hadoop_conf_dir))
hdfs2s3_pid_dir=config['configurations']['hdfs2s3-env']['hdfs2s3_pid_dir']
hdfs2s3_pid_file=format("{hdfs2s3_pid_dir}/hdfs2s3.pid")

hdfs2s3_service_dir=config['configurations']['hdfs2s3-env']['hdfs2s3_service_dir']

#S3
wds_storage_s3_endpoint=config['configurations']['hdfs2s3-env']['wds.storage.s3.endpoint']
wds_storage_s3_access_key=config['configurations']['hdfs2s3-env']['wds.storage.s3.access.key']
wds_storage_s3_secret_key=config['configurations']['hdfs2s3-env']['wds.storage.s3.secret.key']
wds_storage_s3_bucket=config['configurations']['hdfs2s3-env']['wds.storage.s3.bucket']
wds_storage_s3_path=config['configurations']['hdfs2s3-env']['wds.storage.s3.path']


hdfs2s3_application_properties=config['configurations']['hdfs2s3-env']['hdfs2s3.application.properties']


#rangerauditloader
rangerauditloader_service_dir=config['configurations']['ranger-audit-loader-env']['rangerauditloader_service_dir']
rangerauditloader_pid_dir=config['configurations']['ranger-audit-loader-env']['rangerauditloader_pid_dir']
rangerauditloader_pid_file=format("{rangerauditloader_pid_dir}/rangerauditloader.pid")

rangerauditloader_application_properties=config['configurations']['ranger-audit-loader-env']['rangerauditloader.application.properties']

#hadoopmonitor
hm_username = config['configurations']['hadoop_monitor_site']['hm_username']
hm_password = config['configurations']['hadoop_monitor_site']['hm_password']
hadoop_monitor_conf_dir = format("{stack_root}/{stack_version}/hadoop_monitor/config")

hm_hdp_role="{0}/current".format(stack_root)
hm_repo_home_dir=format("{stack_root}/{stack_version}/hadoop_monitor")

hdfs_user='root'
hdfs_group='root'