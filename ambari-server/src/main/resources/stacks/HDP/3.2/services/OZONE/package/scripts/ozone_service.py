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




def ozone_service(
        name,
        action='start_master'):  # 'start' or 'stop' or 'status'
    # initializing the op command variables
    import params

# "cd {ozone_home} ;nohup ./ozone --daemon start scm  > {ozone_log_dir}/ozone.log 2>&1 & echo $! > {ozone_pid_file}")

    if action == 'scm_start':
        # first start ,need init.
        if params.is_scm_needinit() :
          Logger.info('ozone scm  init start...')
          ozone_service('ozone', action='scm_init')
          Logger.info('ozone scm  init finished.')

        cmd = format("cd {ozone_home} ;./bin/ozone --daemon start scm ")
        Execute(cmd,
                user=params.ozone_user
                )

    elif action == 'scm_init':        
      if not os.path.exists(params.ozone_metadata_dirs):
        Directory(params.ozone_metadata_dirs,
              mode=0755,
              cd_access='a',
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
      if not os.path.exists(params.ozone_scm_db_dirs):
        Directory(params.ozone_scm_db_dirs,
              mode=0755,
              cd_access='a',
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
      if not len(params.ozone_scm_ha_ratis_storage_dir) == 0  and not os.path.exists(params.ozone_scm_ha_ratis_storage_dir):
        Directory(params.ozone_scm_ha_ratis_storage_dir,
              mode=0755,
              cd_access='a',
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
      if not len(params.ozone_scm_ha_ratis_snapshot_dir) == 0  and not os.path.exists(params.ozone_scm_ha_ratis_snapshot_dir):
        Directory(params.ozone_scm_ha_ratis_snapshot_dir,
              mode=0755,
              cd_access='a',
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
      cmd = format(
            "cd {ozone_home} ;./bin/ozone scm --init ")
      Logger.info('scm  init start !')
      Execute(cmd, user=params.ozone_user)
      Logger.info('scm finish init!')            


    elif action == 'scm_bootstrap':
        if params.ozone_scm_ratis_enable:
            Logger.info('scm ha enabled,start scm bootstrap...')
            cmd = format(
                "cd {ozone_home} ;./bin/ozone scm --bootstrap ")
            Execute(cmd,
                user=params.ozone_user
                )
            Logger.info('scm bootstrap finish.')

    elif action == 'scm_stop':
        cmd = format(
            "cd {ozone_home} ; ./bin/ozone --daemon stop scm ")
        Execute(cmd,
                user=params.ozone_user
                )
    elif action == 'scm_ha':
        if params.ozone_scm_ratis_enable:
            Logger.info('scm ha enabled,start config scm ha start...')
            ozone_service('ozone', action='scm_stop')
            if not params.is_scm_ha() : 
                Logger.info('need init and botstrap...')
                ozone_service('ozone', action='scm_init')
                ozone_service('ozone', action='scm_bootstrap')
            else:
                  Logger.info('do not need init and botstrap...')
            ozone_service('ozone', action='scm_start')
            Logger.info('scm config ha finish.')

    elif action == 'scm_stop':
        cmd = format(
            "cd {ozone_home} ; ./bin/ozone --daemon stop scm ")
        Execute(cmd,
                user=params.ozone_user
                )
                
    elif action == 'om_start':
        if  params.is_om_needinit() :
          Logger.info('ozone om  init start...')
          ozone_service('ozone', action='om_init')
          Logger.info('ozone om  init finished.')

        cmd = format("cd {ozone_home} ;./bin/ozone --daemon start om ")
        Execute(cmd,
                user=params.ozone_user
                )
    elif action == 'om_init':
      if not os.path.exists(params.ozone_metadata_dirs):
            Directory(params.ozone_metadata_dirs,
              mode=0755,
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
      if not os.path.exists(params.ozone_om_db_dirs):
            Directory(params.ozone_om_db_dirs,
              mode=0755,
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )


      if not os.path.exists(params.ozone_om_ratis_storage_dir):
            Directory(params.ozone_om_ratis_storage_dir,
              mode=0755,
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
      if not os.path.exists(params.ozone_om_ratis_snapshot_dir):
            Directory(params.ozone_om_ratis_snapshot_dir,
              mode=0755,
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )

      cmd = format(
        "cd {ozone_home} ;./bin/ozone om --init ")
      Execute(cmd, user=params.ozone_user)
      Logger.info('om finish init!')

    elif action == 'om_ha':
        if params.ozone_om_ratis_enable:
            Logger.info('om ha enabled,start config scm om start...')
            ozone_service('ozone', action='om_stop')
           # ozone_service('ozone', action='om_init')
            # ozone_service('ozone', action='om_bootstrap')
            ozone_service('ozone', action='om_start')
            Logger.info('scm config ha finish.')

    elif action == 'om_stop':
        cmd = format(
            "cd {ozone_home} ;./bin/ozone --daemon stop om ")
        Execute(cmd,
                user=params.ozone_user
                )
    elif action == 'datanode_start':
        if not os.path.exists(params.dfs_container_ratis_datanode_storage_dir):
            Directory(params.dfs_container_ratis_datanode_storage_dir,
              mode=0755,
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
        if not os.path.exists(params.ozone_scm_datanode_id_dir):
            Directory(params.ozone_scm_datanode_id_dir,
              mode=0755,
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
        if not os.path.exists(params.hdds_datanode_dir):
            Directory(params.hdds_datanode_dir,
              mode=0755,
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
        if not os.path.exists(params.ozone_metadata_dirs):
            Directory(params.ozone_metadata_dirs,
              mode=0755,
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
        cmd = format(
            "cd {ozone_home} ; ./bin/ozone --daemon start datanode ")
        Execute(cmd,
                # not_if=ozone_no_op_test,
                user=params.ozone_user
                )
    elif action == 'datanode_stop':
        cmd = format(
            "cd {ozone_home} ; ./bin/ozone --daemon stop datanode ")
        Execute(cmd,
                # not_if=ozone_no_op_test,
                user=params.ozone_user
                )
    elif action == 'recon_start':
        if not os.path.exists(params.ozone_recon_db_dir):
            Directory(params.ozone_recon_db_dir,
              mode=0755,
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
        if not os.path.exists(params.ozone_om_ratis_storage_dir):
            Directory(params.ozone_om_ratis_storage_dir,
              mode=0755,
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
        if not os.path.exists(params.ozone_recon_om_db_dir):
            Directory(params.ozone_recon_om_db_dir,
              mode=0755,
              cd_access='a',
              owner=params.ozone_user,
              group=params.user_group,
              create_parents=True,
              recursive_ownership=True
              )
        cmd = format(
            "cd {ozone_home} ;./bin/ozone --daemon start recon ")
        Execute(cmd,
                user=params.ozone_user
                )
    elif action == 'recon_stop':
        cmd = format(
            "cd {ozone_home} ; ./bin/ozone --daemon stop recon ")
        Execute(cmd,
                user=params.ozone_user
                )
    elif action == 's3g_start':
        cmd = format(
            "cd {ozone_home} ;./bin/ozone --daemon start s3g ")
        Execute(cmd,
                user=params.ozone_user
                )
    elif action == 's3g_stop':
        cmd = format(
            "cd {ozone_home} ; ./bin/ozone --daemon stop s3g ")
        Execute(cmd,
                user=params.ozone_user
                ) 
    else:
        Logger.info( format("unknown command type: :{action}"))


