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

Ambari Agent

"""
from ambari_commons.os_family_impl import OsFamilyFuncImpl, OsFamilyImpl
from resource_management import *
from resource_management.core.logger import Logger
import os
@OsFamilyFuncImpl(os_family=OsFamilyImpl.DEFAULT)
def hadoop_monitor(type = None, upgrade_type=None):
  import params

  File(os.path.join(params.hadoop_monitor_conf_dir, 'hdfs_agent.yaml'),
       content=Template('hm_yaml.j2'),
       owner=params.hdfs_user,
       group=params.hdfs_group,
       mode=0755
       )

  File(os.path.join(params.hadoop_monitor_conf_dir, 'hbase_agent.yaml'),
       content=Template('hm_yaml.j2'),
       owner=params.hdfs_user,
       group=params.hdfs_group,
       mode=0755
       )

  File(os.path.join(params.hadoop_monitor_conf_dir, 'hive_agent.yaml'),
       content=Template('hm_yaml.j2'),
       owner=params.hdfs_user,
       group=params.hdfs_group,
       mode=0755
       )

  File(os.path.join(params.hadoop_monitor_conf_dir, 'yarn_agent.yaml'),
       content=Template('hm_yaml.j2'),
       owner=params.hdfs_user,
       group=params.hdfs_group,
       mode=0755
       )
  
  File(os.path.join(params.hadoop_monitor_conf_dir, 'hbase_region_agent.yaml'),
       content=Template('hbase_region_yaml.j2'),
       owner=params.hdfs_user,
       group=params.hdfs_group,
       mode=0755
       )


  Link(os.path.join(params.hm_hdp_role, "hadoop_monitor"), action="delete")
  Logger.info("add hm soft links")
  Link(os.path.join(params.hm_hdp_role, "hadoop_monitor"), to=params.hm_repo_home_dir)
