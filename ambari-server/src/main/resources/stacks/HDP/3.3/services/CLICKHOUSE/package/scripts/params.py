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

# server configurations
config = Script.get_config()
stack_root = Script.get_stack_root()
stack_name = default("/hostLevelParams/stack_name", None)

stack_version_unformatted = config['serviceLevelParams']['version']
stack_version_formatted = format_stack_version(stack_version_unformatted)

print ("------------------------------------")
print ("server configuratioins : %s %s" % (stack_root, stack_name))

# Version being upgraded/downgraded to
version = default("/commandParams/version", stack_version_formatted)

# hostname = config['hostname']
hostname = config['agentLevelParams']['hostname'].lower()

print ("hostname : %s %s" % (hostname, version))   # hostname : master 3.0.0.0-512
print ("------------------------------------")

java_home = config['ambariLevelParams']['java_home']
print('java home : ' + java_home)
stack_name = default("/clusterLevelParams/stack_name", None)

env_vars = {
    'JAVA_HOME':java_home,
    'PATH':java_home+'/bin:'+os.environ['PATH'],
    'LANG':'en_US.UTF-8',
    'JAVA_TOOL_OPTIONS': '-Dfile.encoding=UTF-8'
}


clickhouse_user = config['configurations']['clickhouse-env']['clickhouse_user']
clickhouse_group = config['configurations']['clickhouse-env']['clickhouse_group']

#paths
conf_dir = config['configurations']['clickhouse-env']['clickhouse.conf.dir']
pid_dir = "/var/run/clickhouse"
ck_pid_file = format("{pid_dir}/clickhouse.pid")

sasl_kerberos_keytab = config['configurations']['clickhouse-env']['sasl_kerberos_keytab']
sasl_kerberos_principal = config['configurations']['clickhouse-env']['sasl_kerberos_principal']

tcp_port=config['configurations']['clickhouse-env']['tcp_port']
ck_conf = config['configurations']['clickhouse-env']['content']

#kerberos or not
security_enabled  = config['configurations']['cluster-env']['security_enabled']

