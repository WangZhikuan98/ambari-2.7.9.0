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

import sys
from resource_management.libraries.script.script import Script
from resource_management.libraries.functions import stack_select
from resource_management.libraries.functions.constants import StackFeature
from resource_management.libraries.functions.version import format_stack_version
from resource_management.libraries.functions.format import format
from resource_management.libraries.functions.stack_features import check_stack_feature 
from resource_management.core.logger import Logger
from resource_management.core.exceptions import ClientComponentHasNoStatus
from ambari_commons import OSConst
from ambari_commons.os_family_impl import OsFamilyFuncImpl, OsFamilyImpl
from resource_management.core.resources.system import Execute, File

from hadoop_monitor import hadoop_monitor

class HadoopMonitor(Script):

  def install(self, env):
    import params
    env.set_params(params)
    
    self.install_packages(env)
    # hadoopmonitor_install_cmd = "cd /app/appbdp/rpms; yum install -y hadoop_monitor_3_3_2_0_001-1.0.0.3.3.2.0-001.x86_64.rpm"     
    # Execute(hadoopmonitor_install_cmd)
    self.configure(env)

  def configure(self, env, config_dir=None, upgrade_type=None):
    import params
    env.set_params(params)
    hadoop_monitor(config_dir)

  def status(self, env):
    raise ClientComponentHasNoStatus()

if __name__ == "__main__":
  HadoopMonitor().execute()
