#!/usr/bin/env python
import os,re
import resource_management.libraries.functions
from resource_management import *
from ambari_commons.os_check import OSCheck
from ambari_commons.str_utils import cbool, cint
from resource_management.libraries.functions import StackFeature
from resource_management.libraries.functions import conf_select
from resource_management.libraries.functions import get_kinit_path
from resource_management.libraries.functions import stack_select
from resource_management.libraries.functions.default import default
from resource_management.libraries.functions.format import format
from resource_management.libraries.functions.get_stack_version import get_stack_version
from resource_management.libraries.functions.stack_features import check_stack_feature
from resource_management.libraries.functions.version import format_stack_version
from resource_management.libraries.resources.hdfs_resource import HdfsResource
from resource_management.libraries.functions.get_not_managed_resources import get_not_managed_resources
from resource_management.libraries.script.script import Script
import status_params
import functools
import commands

# a map of the Ambari role to the component name
# for use with <stack-root>/current/<component>
SERVER_ROLE_DIRECTORY_MAP = {
  'TEZUI_SERVER' : 'tezui-server',
}

component_directory = Script.get_component_from_role(SERVER_ROLE_DIRECTORY_MAP, "TEZUI_SERVER")
config = Script.get_config()
tmp_dir = Script.get_tmp_dir()
stack_root = Script.get_stack_root()

# New Cluster Stack Version that is defined during the RESTART of a Rolling Upgrade
version = default("/commandParams/version", None)
stack_name = default("/hostLevelParams/stack_name", None)
cluster_name = str(config['clusterName'])

# Java home path
java_home = config["ambariLevelParams"]["java_home"] if "java_home" in config["ambariLevelParams"] else None
http_host = config['agentLevelParams']['hostname']
hostname_lowercase = config['agentLevelParams']['hostname'].lower()
http_port = config['configurations']['tezui-env']['http_port']
tezui_pid_dir = config['configurations']['tezui-env']['tezui_pid_dir']
tezui_log_dir = config['configurations']['tezui-env']['tezui_log_dir']
tezui_server_pid_file = os.path.join(tezui_pid_dir, 'tezui-server.pid')
tezui_log_file = os.path.join(tezui_log_dir, 'tezui.log')
tezui_start_log_file = os.path.join(tezui_log_dir, 'tezui_start.log')
tezui_stop_log_file = os.path.join(tezui_log_dir, 'tezui_stop.log')
 
tezui_user = config['configurations']['tezui-env']['tezui_user']
tezui_group = config['configurations']['tezui-env']['tezui_group'] 
user_group = config['configurations']['cluster-env']['user_group']

#cmd = "/usr/bin/hdp-select versions"
#tezui_install_dir = '/usr/hdp/'+commands.getoutput(cmd)
tezui_install_dir='/usr/hdp/current'
tezui_dir = format('{tezui_install_dir}/tezui')
tezui_conf_dir = "/etc/tezui/conf"
tezui_bin_dir = format('{tezui_dir}/sbin')


# configurations of Yarn
yarn_timeline_service_webapp_address = config['configurations']['yarn-site']['yarn.timeline-service.webapp.address']
yarn_resourcemanager_webapp_address = config['configurations']['yarn-site']['yarn.resourcemanager.webapp.address']


tezuiassistant_config_properties_content = config['configurations']['tezuiassistant-config-properties']['content']
tezuiassistant_log4j_properties_content = config['configurations']['tezuiassistant-log4j-properties']['content']
tezui_configs_js_content = config['configurations']['tezui-configs-js']['content']

#knox

# configurations of Knox
knox_proxy_enable = "false"
knox_hosts = default("/clusterHostInfo/knox_gateway_hosts", [])
if knox_hosts is not None and len(knox_hosts) > 0:
  knox_hosts.sort()
  knox_host = knox_hosts[0]
  knox_port = default("/configurations/gateway-site/gateway.port", "8443")
  knox_proxy_enable = "true"
  

# configurations of security
hostname = config['agentLevelParams']['hostname']
kinit_path_local = get_kinit_path(default('/configurations/kerberos-env/executable_search_paths', None))
security_enabled = config['configurations']['cluster-env']['security_enabled']
if security_enabled:
  tezui_principal = config['configurations']['tezui-env']['tezui_principal']
  tezui_keytab = config['configurations']['tezui-env']['tezui_keytab']

  yarn_principal_value = default("yarn-site/yarn.timeline-service.principal", "yarn/_HOST@@EXAMPLE.COM")
  yarn_principal = yarn_principal_value.replace('_HOST',hostname.lower())


  
  
  
