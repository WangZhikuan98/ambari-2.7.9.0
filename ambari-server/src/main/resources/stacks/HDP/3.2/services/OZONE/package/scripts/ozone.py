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
import os
from ambari_commons.os_family_impl import OsFamilyFuncImpl, OsFamilyImpl
from resource_management import *


@OsFamilyFuncImpl(os_family=OsFamilyImpl.DEFAULT)
def ozone(name=None):
    import params

    Directory(params.ozone_log_dir_prefix,
              owner=params.ozone_user,
              create_parents=True,
              group=params.user_group,
              mode=0775
              )

    Directory(params.ozone_pid_dir_prefix,
              owner=params.ozone_user,
              create_parents=True,
              group=params.user_group,
              mode=0775
              )
              

    Directory(params.ozone_log_dir,
              owner=params.ozone_user,
              create_parents=True,
              group=params.user_group,
              mode=0755
              )

    Directory(params.ozone_pid_dir,
              owner=params.ozone_user,
              create_parents=True,
              group=params.user_group,
              mode=0755
              )

 

    XmlConfig("ozone-site.xml",
            conf_dir=params.ozone_conf_dir,
            configurations=params.config['configurations']['ozone-site'],
            configuration_attributes=params.config['configuration_attributes']['ozone-site'],
            owner=params.ozone_user,
            group=params.user_group,
            mode=0644
    )

    ozone_env_sh_template = params.config['configurations']['ozone-env']['content']


    File(os.path.join(params.ozone_conf_dir, "ozone-env.sh"),
       owner=params.ozone_user,
       group=params.user_group,
       mode=0755,
       content=InlineTemplate(ozone_env_sh_template)
    )

    XmlConfig("core-site.xml",
                conf_dir=params.ozone_conf_dir,
                # configurations=params.config['configurations']['core-site'],
                # configuration_attributes=params.config['configurationAttributes']['core-site'],
                configurations=params.core_site_configurations,
                configuration_attributes=params.core_site_attributes,
                owner=params.ozone_user,
                group=params.user_group,
                mode=0644
      )

    File(os.path.join(params.ozone_conf_dir, "hadoop-metrics2.properties"),
       owner = params.ozone_user,
       group = params.user_group,
       mode = 0644,
       content = Template("hadoop-metrics2-ozone.properties.j2")
   )

   