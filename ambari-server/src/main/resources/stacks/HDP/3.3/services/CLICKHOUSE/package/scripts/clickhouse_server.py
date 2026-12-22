#!/usr/bin/env python
# -*- coding: utf-8 -*--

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
from clickhouse import clickhouse
import time


class ClickhouseServer(Script):
    def install(self, env):
        config = Script.get_config()
        Logger.info("config['clusterHostInfo']: {0} ".format(config['clusterHostInfo']))
        import params
        env.set_params(params)
        
        # cmd = "cd /app/appbdp/rpms; yum install -y clickhouse_3_3_2_0_001-1.0.2.3.3.2.0-1.0.2.x86_64.rpm"
        # Execute(cmd)
        self.install_packages(env)
        Logger.info("Install clickhouse server success")
        
    def start(self,env):
        import params
        env.set_params(params)
        self.configure(env)

        cmd2 = 'ps -ef | grep ck_check_period | grep -v grep | awk \'{print $2}\' | xargs kill -9'
        Execute(cmd2, user = params.clickhouse_user, ignore_failures = True)
          
        time.sleep(5)

        cmd = "nohup sh {0}/ck_check_period.sh > {0}/log.log  2>&1 &".format(params.conf_dir)
        Logger.info ("Start cmd: " + cmd)
        Execute(cmd, user = params.clickhouse_user, environment=params.env_vars,logoutput=True)

        tryTimes = 5
        while ( tryTimes>0 ):
          Execute('ps -ef | grep \'clickhouse server\'| grep -v grep | awk \'{print $2}\' > ' + params.ck_pid_file, user = params.clickhouse_user)
          master_pid = get_user_call_output.get_user_call_output(format("head -n 1 {ck_pid_file}"), user = params.clickhouse_user, is_checked_call=False)[1]
          Logger.info(format('start clickhouse, master_pid : {master_pid} '))
          if(master_pid != ''):
            Execute("first_line=$(head -n 1 {0} ) ; echo $first_line >  {0} ".format(params.ck_pid_file), user=params.clickhouse_user)
            break
          else :
            Logger.info('waiting for clickhouse start...')
            time.sleep(10)
            tryTimes = tryTimes-1
        if (tryTimes == 0 ):
           Logger.error('start clickhouse error,pls check logs.')
           raise Fail("start clickhouse failed")
           
        time.sleep(10)
        Execute("chmod -R 755 {}".format(params.conf_dir))
        Logger.info(format("Start clickhouse server success"))

        Logger.info("Start clickhouse server success")
    
    def stop(self,env):
        import params
        env.set_params(params)
        cmd = 'ps -ef | grep clickhouse | grep -v grep | awk \'{print $2}\' | xargs kill -9'
        Execute(cmd, user = params.clickhouse_user, ignore_failures = True)

        cmd2 = 'ps -ef | grep ck_check_period | grep -v grep | awk \'{print $2}\' | xargs kill -9'
        Execute(cmd2, user = params.clickhouse_user, ignore_failures = True)

        Logger.info ("Stop cmd: " + cmd) 
        File([params.ck_pid_file],action = "delete") 
        Logger.info("Stop clickhouse server success")

    def configure(self, env):
        import params
        env.set_params(params)
        clickhouse()

        cmd1 = "chown -R {0}:{1} /app/appbdp".format(params.clickhouse_user, params.clickhouse_group)
        Execute (cmd1)

        cmd2 = "chown -R {0}:{1} {2}".format(params.clickhouse_user, params.clickhouse_group, params.pid_dir)
        Execute (cmd2)
        
        Logger.info("Configure clickhouse server success")
        
    def status(self, env):
        import params
        env.set_params(params)
        Execute('ps -ef | grep \'clickhouse server\'| grep -v grep | awk \'{print $2}\' > ' + params.ck_pid_file, user = params.clickhouse_user)
        check_process_status(params.ck_pid_file)
        # Logger.info("Check clickhouse server success")

if __name__ == "__main__":
    ClickhouseServer().execute()



