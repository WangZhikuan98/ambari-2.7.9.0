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
from ozone import ozone
from ozone_service import ozone_service
from resource_management import *
from resource_management import *
from resource_management.libraries.functions import check_process_status


class OzoneStorageManager(Script):
    def install(self, env):
        import params
        env.set_params(params)
        # configure the correct package name(metainfo.xml) so that stack-select can find it
        self.install_packages(env)
        Logger.info('install ozone scm server successfully!')

    def configure(self, env):
        import params
        env.set_params(params)
        ozone(name='ozone')
        Logger.info('configure ozone scm server successfully!')

    def start(self, env):
        import params
        env.set_params(params)
        self.configure(env)  # for security reason
        ozone_service('ozone', action='scm_start')
        Logger.info('start ozone scm server successfully!')

    def stop(self, env):
        import params
        env.set_params(params)
        ozone_service('ozone', action='scm_stop')
        Logger.info('stop ozone scm server successfully!')

    def restart(self, env):
        self.stop(env)
        self.start(env)

    def status(self, env):
        import params
        check_process_status(params.ozone_scm_pid_file)


    def init(self, env):
        import params
        env.set_params(params)
        self.configure(env)  # for security reason
        ozone_service('ozone', action='scm_init')
        Logger.info('init ozone scm server successfully!')

    def bootstrap(self, env):
        import params
        env.set_params(params)
        self.configure(env)  # for security reason
        ozone_service('ozone', action='scm_bootstrap')
        Logger.info('bootstrap ozone scm server successfully!')

    def ha(self, env):
        import params
        env.set_params(params)
        self.configure(env)  # for security reason
        ozone_service('ozone', action='scm_ha')
        Logger.info(' ozone scm  ha command execute successfully!')  
 

    def get_pid_files(self):
        import params
        return [params.ozone_scm_pid_file]


if __name__ == "__main__":
    OzoneStorageManager().execute()

