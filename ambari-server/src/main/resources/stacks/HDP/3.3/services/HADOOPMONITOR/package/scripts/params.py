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

Ambari Agent

"""
import status_params

from resource_management.libraries.functions.default import default
from resource_management.libraries.script.script import Script
from resource_management.core.logger import Logger


# server configurations
config = Script.get_config()
tmp_dir = Script.get_tmp_dir()

Logger.info("Default system config:" + str(config))

stack_version_formatted = status_params.stack_version_formatted
stack_root = status_params.stack_root
#Logger.info("stack_root: " + str(stack_root))

stack_name = status_params.stack_name
component_directory = status_params.component_directory

# New Cluster Stack Version that is defined during the RESTART of a Rolling Upgrade
#version = default("/commandParams/version", None)
#Logger.info("stack_version: " + str(version))

seatunnel_stack_version=default("/repositoryFile/repoVersion",None)
stack_conf_dir = "{0}/{1}/hadoop_monitor/config".format(stack_root,seatunnel_stack_version)
Logger.info("stack_conf_dir: " + str(stack_conf_dir))


hm_hdp_role="{0}/current".format(stack_root)  #/usr/hdp/current
hm_repo_home_dir="{0}/{1}/hadoop_monitor".format(stack_root,seatunnel_stack_version)

hm_username = config['configurations']['hadoop_monitor_site']['hm_username']
hm_password = config['configurations']['hadoop_monitor_site']['hm_password']
#Logger.info("hm_password: " + str(hm_password))

hdfs_user = "root"
hdfs_group = "root"
