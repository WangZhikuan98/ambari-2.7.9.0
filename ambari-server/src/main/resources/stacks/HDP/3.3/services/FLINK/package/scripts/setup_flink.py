#!/usr/bin/python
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

import sys
import fileinput
import shutil
import os
import socket

from urlparse import urlparse
from resource_management.core.exceptions import ComponentIsNotRunning
from resource_management.core.logger import Logger
from resource_management.core import shell
from resource_management.core.source import Template, InlineTemplate
from resource_management.core.resources.system import Directory, File
from resource_management.libraries.functions.generate_logfeeder_input_config import generate_logfeeder_input_config
from resource_management.libraries.resources.properties_file import PropertiesFile
from resource_management.libraries.functions.version import format_stack_version
from resource_management.libraries.functions.stack_features import check_stack_feature
from resource_management.libraries.functions.constants import StackFeature
from resource_management.libraries.functions.default import default
from resource_management.libraries.functions.format import format
from resource_management.libraries.functions import lzo_utils
from resource_management.libraries.resources.xml_config import XmlConfig

def setup_flink(env, type, upgrade_type = None, action = None):
  import params

  # ensure that matching LZO libraries are installed for Flink
  lzo_utils.install_lzo_if_needed()

  Directory([params.flink_pid_dir, params.flink_log_dir],
            owner=params.flink_user,
            group=params.user_group,
            mode=0775,
            create_parents = True
  )
  if type == 'server' and action == 'config':
    Directory(params.flink_lib_dir,
              owner=params.flink_user,
              group=params.user_group,
              create_parents = True,
              mode=0775
    )

    Directory(params.flink_history_store_path,
              owner=params.flink_user,
              group=params.user_group,
              create_parents = True,
              mode=0775
    )

    params.HdfsResource(params.flink_hdfs_user_dir,
                       type="directory",
                       action="create_on_execute",
                       owner=params.flink_user,
                       mode=0775
    )



  flink_env = dict(params.config['configurations']['flink-conf'])

#   if params.security_enabled:
#     flink_env.pop("security.kerberos.login.principal")
#     flink_env.pop("security.kerberos.login.keytab")
#     flink_env['security.kerberos.login.principal'] = flink_env['security.kerberos.login.principal'].replace('_HOST', socket.getfqdn().lower())

 
#    if params.security_enabled:
#     spark2_defaults.pop("history.server.spnego.kerberos.principal")
#     spark2_defaults.pop("history.server.spnego.keytab.file")
#     spark2_defaults['spark.history.kerberos.principal'] = spark2_defaults['spark.history.kerberos.principal'].replace('_HOST', socket.getfqdn().lower())

 

  # create flink-conf.yaml in etc/conf dir
  File(os.path.join(params.flink_conf, 'flink-conf.yaml'),
       owner=params.flink_user,
       group=params.flink_group,
       content=InlineTemplate(params.flink_conf_yaml),
       mode=0644,
  )

  #create log4j.properties in etc/conf dir
  File(os.path.join(params.flink_conf, 'log4j.properties'),
       owner=params.flink_user,
       group=params.flink_group,
       content=params.flink_log4j_properties,
       mode=0644,
  )

  #create log4j-cli.properties in etc/conf dir
  File(os.path.join(params.flink_conf, 'log4j-cli.properties'),
       owner=params.flink_user,
       group=params.flink_group,
       content=params.flink_log4j_cli_properties,
       mode=0644,
  )
 
  #create log4j-console.properties in etc/conf dir
  File(os.path.join(params.flink_conf, 'log4j-console.properties'),
       owner=params.flink_user,
       group=params.flink_group,
       content=params.flink_log4j_console_properties,
       mode=0644,
  )

  #create log4j-session.properties in etc/conf dir
  File(os.path.join(params.flink_conf, 'log4j-session.properties'),
       owner=params.flink_user,
       group=params.flink_group,
       content=params.flink_log4j_session_properties,
       mode=0644,
  )

  #create logback.xml in etc/conf dir
  File(os.path.join(params.flink_conf, 'logback.xml'),
       owner=params.flink_user,
       group=params.flink_group,
       content=params.flink_logback_xml,
       mode=0644,
  )

  #create logback-console.xml in etc/conf dir
  File(os.path.join(params.flink_conf, 'logback-console.xml'),
       owner=params.flink_user,
       group=params.flink_group,
       content=params.flink_logback_console_xml,
       mode=0644,
  )

  #create logback.xml in etc/conf dir
  File(os.path.join(params.flink_conf, 'logback-session.xml'),
       owner=params.flink_user,
       group=params.flink_group,
       content=params.flink_logback_session_xml,
       mode=0644,
  )

  # create test init.sql
  File(os.path.join(params.flink_home, 'test/init.sql'),
       content=Template("test_init.sql.j2"),
       mode=0777
     )

  effective_version = params.version if upgrade_type is not None else params.stack_version_formatted
  if effective_version:
    effective_version = format_stack_version(effective_version)



