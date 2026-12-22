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
from hdfs2s3 import HDFS2S3
import time

class HDFS2S3Server(Script):
    def install(self, env):
        config = Script.get_config()
        Logger.info("config['clusterHostInfo']: {0} ".format(config['clusterHostInfo']))
        import params
        env.set_params(params)

        self.install_packages(env)
        # hdfs2s3_install_cmd = "cd /app/appbdp/rpms; yum install -y hdfs2s3_3_3_2_0_001-1.0.0.3.3.2.0-1.0.0.x86_64.rpm"
        # Execute(hdfs2s3_install_cmd)
        Logger.info(format("Install hdfs2s3 server success"))

    def start(self, env):
        import params
        env.set_params(params)
        self.configure(env)
        time.sleep(10)

        cmd = "cd {0};nohup sh {1}/start_hdfstos3.sh > {1}/log.log 2>&1 &".format(params.hdfs2s3_service_dir, params.hdfs2s3_service_dir)

        Execute(cmd, user = params.service_user, environment=params.env_vars)
        
        tryTimes = 5
        while ( tryTimes > 0 ):
          Execute('jps | grep \'hdfs2object-storage\' | grep -v grep | awk \'{print $1 }\' >' + params.hdfs2s3_pid_file, user = params.service_user, environment=params.env_vars)
          master_pid = get_user_call_output.get_user_call_output(format("head -n 1 {hdfs2s3_pid_file}"), user = params.service_user, is_checked_call=False)[1]
          Logger.info(format('start hdfs2s3, master_pid : {master_pid} '))
          if(master_pid != ''):
            Execute("first_line=$(head -n 1 {0} ) ; echo $first_line >  {0} ".format(params.hdfs2s3_pid_file),user=params.service_user)
            break
          else :
            Logger.info('waiting for hdfs2s3 start...')
            time.sleep(10)
            tryTimes = tryTimes-1
        if (tryTimes == 0):
           Logger.error('start hdfs2s3 error, pls check logs.')
           raise Fail("start hdfs2s3 failed")

        Logger.info(format("Start hdfs2s3 server success"))
        
        
    def stop(self, env):
        import params
        env.set_params(params)
        cmd1 = 'jps | grep \'hdfs2object-storage\' | grep -v grep | awk \'{print $1}\' | xargs kill -9'
        Execute(cmd1, user = params.service_user ,ignore_failures = True, environment=params.env_vars)
        
        time.sleep(5)
        File([params.hdfs2s3_pid_file],action="delete")
        Logger.info(format("Stop hdfs2s3 server success"))

    def configure(self, env):
        import params
        env.set_params(params)
        HDFS2S3()

        cmd1 = "chown -R {0}:{1} {2}".format(params.service_user, params.service_group, params.utools_rootdir)
        Execute (cmd1)

        cmd2 = "chown -R {0}:{1} {2}".format(params.service_user, params.service_group, params.hdfs2s3_service_dir)
        Execute (cmd2)
 
        Logger.info(format("Configure hdfs2s3 server success"))
        
    def status(self, env):
        import params
        env.set_params(params)
        Execute('jps | grep \'hdfs2object-storage\' | grep -v grep | awk \'{print $1 }\' >' + params.hdfs2s3_pid_file, user = params.service_user, environment=params.env_vars)
        check_process_status(params.hdfs2s3_pid_file)

if __name__ == "__main__":
    HDFS2S3Server().execute()



