#!/usr/bin/env python

'''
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
'''
import socket
import tarfile
import time
import os
import shutil
import glob
from contextlib import closing

from resource_management.libraries.script.script import Script
from resource_management.libraries.resources.hdfs_resource import HdfsResource
from resource_management.libraries.functions.copy_tarball import copy_to_hdfs, get_tarball_paths
from resource_management.libraries.functions import format
from resource_management.core.resources.system import File, Execute
from resource_management.libraries.functions.version import format_stack_version
from resource_management.libraries.functions.stack_features import check_stack_feature
from resource_management.libraries.functions.check_process_status import check_process_status
from resource_management.libraries.functions.constants import StackFeature
from resource_management.libraries.functions.show_logs import show_logs
from resource_management.core.shell import as_sudo
from resource_management.core.exceptions import ComponentIsNotRunning
from resource_management.core.logger import Logger

CHECK_COMMAND_TIMEOUT_DEFAULT = 60.0

def make_tarfile(output_filename, source_dirs):
  try:
    os.remove(output_filename)
  except OSError:
    pass
  parent_dir=os.path.dirname(output_filename)
  if not os.path.exists(parent_dir):
    os.makedirs(parent_dir)
  os.chmod(parent_dir, 0711)
  with closing(tarfile.open(output_filename, "w:gz")) as tar:
    for dir in source_dirs:
      for file in os.listdir(dir):
        tar.add(os.path.join(dir,file),arcname=file)
  os.chmod(output_filename, 0644)


def flink_service(name, upgrade_type=None, action=None):
  import params

  if action == 'start':

    effective_version = params.version if upgrade_type is not None else params.stack_version_formatted
    if effective_version:
      effective_version = format_stack_version(effective_version)

    if name == 'jobhistoryserver' :
      # create & copy flink-hdp-yarn-archive.tar.gz to hdfs
      if not params.sysprep_skip_copy_tarballs_hdfs:
        flink_local_lib_dir = os.path.join(params.flink_home, "lib")
        num_files = len([filename for filename in os.listdir(flink_local_lib_dir) if os.path.exists(os.path.join(flink_local_lib_dir, filename))])
        Logger.info("Found %d files/directories inside Atlas Hive hook impl directory %s"% (num_files, flink_local_lib_dir))

        #{{default_fs}}/{{stack_name.lower()}}/apps/{{version}}/flink/
        flink_hdfs_lib_dir = os.path.join(params.default_fs, params.stack_name.lower(),"apps",params.version,"flink","lib")

        Logger.info(format("Parsed flink sharelib = {flink_hdfs_lib_dir} and will attempt to copy/replace {num_files} files to it from {flink_local_lib_dir}"))

        params.HdfsResource(flink_hdfs_lib_dir,
                      type="directory",
                      action="create_on_execute",
                      source=flink_local_lib_dir,
                      user=params.hdfs_user,
                      owner=params.flink_user,
                      group=params.user_group,
                      mode=0775,
                      recursive_chown=True,
                      recursive_chmod=True,
                      replace_existing_files=True
                      )

        Logger.info("Copying Atlas Hive hook properties file to Oozie Sharelib in DFS.")

      # create flink history directory
      params.HdfsResource(params.flink_archive_jobmanager_dir,
                          type="directory",
                          action="create_on_execute",
                          owner=params.flink_user,
                          group=params.user_group,
                          mode=0777,
                          recursive_chmod=True
                          )
      params.HdfsResource(None, action="execute")


    if params.security_enabled:
      flink_kinit_cmd = format("{kinit_path_local} -kt {flink_kerberos_keytab} {flink_principal}; ")
      Execute(flink_kinit_cmd, user=params.flink_user)

     

    if name == 'jobhistoryserver' :

      historyserver_no_op_test = as_sudo(["test", "-f", params.flink_history_server_pid_file]) + " && " + as_sudo(["pgrep", "-F", params.flink_history_server_pid_file])
      try:
        Execute(params.flink_history_server_start,
                user=params.flink_user,
                environment={'JAVA_HOME': params.java_home},
                not_if=historyserver_no_op_test)
      except:
        show_logs(params.flink_log_dir, user=params.flink_user)
        raise


  elif action == 'stop':
    if name == 'jobhistoryserver' :
      try:
        Execute(format('{flink_history_server_stop}'),
                user=params.flink_user,
                environment={'JAVA_HOME': params.java_home}
        )
      except:
        show_logs(params.flink_log_dir, user=params.flink_user)
        raise
      File(params.flink_history_server_pid_file,
        action="delete"
      )



