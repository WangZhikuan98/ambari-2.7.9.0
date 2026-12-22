#!/usr/bin/env python

import os
import socket
from resource_management import *

  
RESULT_CODE_OK = 'OK'
RESULT_CODE_CRITICAL = 'CRITICAL'
RESULT_CODE_UNKNOWN = 'UNKNOWN'

def execute(configurations={}, parameters={}, host_name=None):

  config = Script.get_config()
  seatunnel_worker_pid_dir=config['configurations']['seatunnel-env']['seatunnel_pid_dir_prefix'].rstrip("/") #/var/run/seatunnel
  seatunnel_worker_pid_file=format("{seatunnel_worker_pid_dir}/seatunnel/seatunnel-seatunnel-worker.pid")
#  Logger.info("seatunnel_worker_pid_file: " + seatunnel_worker_pid_file)

  if host_name is None:
    host_name = socket.getfqdn()

  sea_worker_process_running = False

  if(os.path.exists(seatunnel_worker_pid_file)):
      sea_worker_process_running = True

  alert_state = RESULT_CODE_OK if sea_worker_process_running else RESULT_CODE_CRITICAL

  alert_label = 'Seatunnel Worker is running on {0}' if sea_worker_process_running else 'Seatunnel Worker is NOT running on {0}'
  alert_label = alert_label.format(host_name)

  return (alert_state, [alert_label])

