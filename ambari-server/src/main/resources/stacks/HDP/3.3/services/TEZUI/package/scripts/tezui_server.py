import sys, os, pwd, grp, signal, time
from resource_management import *
from subprocess import call
from resource_management.libraries.script.script import Script
from tezui_service import tezui_service
from tezui import tezui


class tezui_server(Script):
  """
  Contains the interface definitions for methods like install, 
  start, stop, status, etc. for the TezUI Server
  """
  def install(self, env):
    config = Script.get_config()
    Logger.info("config['clusterHostInfo']: {0} ".format(config['clusterHostInfo']))
    # Import properties defined in -config.xml file from params class
    import params
    env.set_params(params)
    self.install_packages(env)
    self.configure(env)

  def configure(self, env):
    import params
    env.set_params(params)
    tezui(name = 'tezui_server')
    
  def start(self, env):
    import params
    self.configure(env)
    tezui_service('tezui_server', action='start', upgrade_type=None)
 
  def stop(self, env):
    import params
    env.set_params(params)
    tezui_service('tezui_server', action='stop', upgrade_type=None)
 
  def status(self, env):
    import status_params
    env.set_params(status_params)
    #use built-in method to check status using pidfile
    check_process_status(status_params.tezui_server_pid_file)

  def get_user(self):
    import params
    return params.tezui_user

  def get_log_folder(self):
    import params
    return params.tezui_log_dir

  def get_pid_files(self):
    import status_params
    return [status_params.tezui_server_pid_file]
 
if __name__ == "__main__":
  tezui_server().execute()
