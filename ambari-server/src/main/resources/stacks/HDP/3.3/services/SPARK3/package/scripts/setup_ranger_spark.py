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
from common_setup_actions import create_atlas_configs, check_sac_jar

def setup_ranger_spark(upgrade_type=None, service_name=None):
  import params

  if params.enable_ranger_spark3:

    stack_version = None

    if upgrade_type is not None:
      stack_version = params.version

    if params.retryAble:
      Logger.info("Spark3: Setup ranger: command retry enables thus retrying if ranger admin is down !")
    else:
      Logger.info("Spark3: Setup ranger: command retry not enabled thus skipping if ranger admin is down !")

    if params.xa_audit_hdfs_is_enabled:
      try:
        params.HdfsResource("/ranger/audit",
                           type="directory",
                           action="create_on_execute",
                           owner=params.hdfs_user,
                           group=params.user_group,
                           mode=0755,
                           recursive_chmod=True
        )
        params.HdfsResource("/ranger/audit/spark3",
                           type="directory",
                           action="create_on_execute",
                           owner=params.spark_user,
                           group=params.user_group,
                           mode=0777,
                           recursive_chmod=True
        )
        params.HdfsResource("/ranger/audit/sparkSql",
                           type="directory",
                           action="create_on_execute",
                           owner=params.spark_user,
                           group=params.user_group,
                           mode=0777,
                           recursive_chmod=True
        )
        params.HdfsResource(None, action="execute")
        
        Directory(params.xasecure_audit_destination_hdfs_batch_filespool_dir,
              owner=params.spark_user,
              group=params.user_group,
              create_parents = True,
              cd_access = "a",
              mode=0775
         )
        Directory(params.xasecure_audit_destination_solr_batch_filespool_dir,
              owner=params.spark_user,
              group=params.user_group,
              create_parents = True,
              cd_access = "a",
              mode=0775
         )
      except Exception, err:
        Logger.exception("Audit directory creation in HDFS for SPARK3 Ranger plugin failed with error:\n{0}".format(err))

    #ranger_plugin_spark_policy_cachedir
    try:
         Directory(params.ranger_plugin_spark_policy_cachedir,
              owner=params.spark_user,
              group=params.user_group,
              create_parents = True,
              cd_access = "a",
              mode=0775
         )

    except Exception, err:
        Logger.exception("Audit local cache directory for SPARK3 Ranger plugin failed with error:\n{0}".format(err))
 
  else:
    Logger.info('Ranger Spark3 plugin is not enabled')
    
 
  ranger_spark3_audit = params.config['configurations']['ranger-spark3-audit']
  XmlConfig("ranger-spark-audit.xml",
          conf_dir=params.spark_conf,
          configurations=ranger_spark3_audit,
          owner=params.spark_user,
          group=params.user_group,
          mode=0755)
          
  ranger_spark3_policymgr_ssl = params.config['configurations']['ranger-spark3-policymgr-ssl']
  XmlConfig("ranger-policymgr-ssl.xml",
          conf_dir=params.spark_conf,
          configurations=ranger_spark3_policymgr_ssl,
          owner=params.spark_user,
          group=params.user_group,
          mode=0755)
          
  ranger_spark3_security = params.config['configurations']['ranger-spark3-security']
  XmlConfig("ranger-spark-security.xml",
          conf_dir=params.spark_conf,
          configurations=ranger_spark3_security,
          owner=params.spark_user,
          group=params.user_group,
          mode=0755) 

          
