#!/usr/bin/env python
# -*- coding: utf-8 -*--
import os
from resource_management import Script
from resource_management.core.logger import Logger
from resource_management.core.resources.system import Execute, File
from resource_management.libraries.functions import stack_select
from resource_management.libraries.functions import Direction
from resource_management.libraries.functions.format import format
from resource_management.libraries.functions.check_process_status import check_process_status
from resource_management.libraries.functions import StackFeature
from resource_management.libraries.functions.stack_features import check_stack_feature
from resource_management.libraries.functions.show_logs import show_logs
from resource_management.core.resources.system import Directory, Execute, File, Link
from resource_management.libraries.functions import get_user_call_output
from resource_management.core.exceptions import Fail
from fsimage import Fsimage
import time

class FsimageServer(Script):
    def install(self, env):
        config = Script.get_config()
        Logger.info("config['clusterHostInfo']: {0} ".format(config['clusterHostInfo']))
        import params
        env.set_params(params)

        self.install_packages(env)
        # fsimage_install_cmd = "cd /app/appbdp/rpms; yum install -y fsimage_3_3_2_0_001-1.0.2.3.3.2.0-1.0.2.x86_64.rpm"     
        # Execute(fsimage_install_cmd)
        Logger.info(format("Install fsimage server success"))

        chmod_cmd = "chmod -R 755 {}".format(params.bdp_hadoop_filesystem_image_dir)
        Execute(chmod_cmd)

    def start(self, env):
        import params
        env.set_params(params)
        self.configure(env)
        time.sleep(10)
        cmd2 = 'ps -ef | grep check_hourly | grep -v grep | awk \'{print $2}\' | xargs kill -9'
        Execute(cmd2, user = params.service_user, ignore_failures = True)

        time.sleep(10)
        
        if params.security_enabled:
            cmd = "cd {0};nohup sh {0}/fsimage_kerberos_check_hourly.sh > {1}/log.log 2>&1 &".format(params.fsimage_service_dir, params.fsimage_service_dir)
        else:
            cmd = "cd {0};nohup sh {0}/fsimage_no_authen_check_hourly.sh > {1}/log.log 2>&1 &".format(params.fsimage_service_dir, params.fsimage_service_dir)
        Execute(cmd, user = params.service_user, environment=params.env_vars,logoutput=True)
        
        tryTimes = 5
        while ( tryTimes > 0 ):
          Execute('jps | grep \'fs-image\' | grep -v grep | awk \'{print $1 }\' >' + params.fsimage_pid_file, user = params.service_user,environment=params.env_vars,logoutput=True )
          master_pid = get_user_call_output.get_user_call_output(format("head -n 1 {fsimage_pid_file}"), user = params.service_user, is_checked_call=False)[1]
          Logger.info(format('start fsimage, master_pid : {master_pid} '))
          if(master_pid != ''):
            Execute("first_line=$(head -n 1 {0} ) ; echo $first_line >  {0} ".format(params.fsimage_pid_file),user=params.service_user)
            break
          else :
            Logger.info('waiting for fsimage start...')
            time.sleep(10)
            tryTimes = tryTimes-1
        if (tryTimes == 0):
           Logger.error('start fsimage error, pls check logs.')
           raise Fail("start fsimage failed")

        Logger.info(format("Start fsimage server success"))
        
        
    def stop(self, env):
        import params
        env.set_params(params) 

        cmd1 = 'jps | grep \'fs-image\' | grep -v grep | awk \'{print $1}\' | xargs kill -9'
        Execute(cmd1, user = params.service_user ,ignore_failures = True, environment=params.env_vars)

        cmd2 = 'ps -ef | grep check_hourly | grep -v grep | awk \'{print $2}\' | xargs kill -9'
        Execute(cmd2, user = params.service_user, ignore_failures = True)

        time.sleep(5)
        File([params.fsimage_pid_file],action="delete")
        Logger.info(format("Stop fsimage server success"))

    def configure(self, env):
        import params
        env.set_params(params)
        Fsimage()

        cmd1 = "chown -R {0}:{1} {2}".format(params.service_user, params.service_group, params.utools_rootdir)
        Execute (cmd1)

        cmd2 = "chown -R {0}:{1} {2}".format(params.service_user, params.service_group, params.fsimage_pid_dir)
        Execute (cmd2)

        Logger.info(format("Configure fsimage server success"))
        
    def status(self, env):
        import params
        env.set_params(params)
        Execute('jps | grep \'fs-image\' | grep -v grep | awk \'{print $1 }\' >' + params.fsimage_pid_file, user = params.service_user ,environment=params.env_vars)
        check_process_status(params.fsimage_pid_file)

if __name__ == "__main__":
    FsimageServer().execute()



