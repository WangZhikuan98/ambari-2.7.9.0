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
from resource_management import *
import os
from ambari_commons.os_family_impl import OsFamilyFuncImpl, OsFamilyImpl


def tezui_service(name, action='start', upgrade_type=None):
    # initializing the op command variables
    import params 
    
    tezuiExecEnv={'JAVA_HOME': params.java_home
                      }
    if action == 'start':
      Execute(format("{tezui_bin_dir}/start.sh > {tezui_start_log_file} 2>&1 &"),
          environment=tezuiExecEnv,
          user=params.tezui_user
        )
      Execute ('ps -ef | grep tezui | grep tomcat | grep -v grep | awk \'{print $2}\' > ' + params.tezui_server_pid_file, user=params.tezui_user)


    elif action == 'stop': 
      Execute(format("{tezui_bin_dir}/stop.sh > {tezui_stop_log_file} 2>&1 &"),
          environment=tezuiExecEnv,
          user=params.tezui_user
        )    
      # Kill the process of TezUI
      Execute ('ps -ef | grep tezui | grep tomcat | grep -v grep | awk  \'{print $2}\' | xargs kill -9', user=params.tezui_user, ignore_failures=True)
      File(params.tezui_server_pid_file,
        action = "delete",
        owner = params.tezui_user
      )
     
    else:
        Logger.info( format("unknown command type: :{action}"))

