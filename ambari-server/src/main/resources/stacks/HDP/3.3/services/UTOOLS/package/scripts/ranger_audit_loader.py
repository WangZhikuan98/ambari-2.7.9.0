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
import collections
import os

from resource_management.libraries.functions.version import format_stack_version
from resource_management.libraries.resources.properties_file import PropertiesFile
from resource_management.libraries.resources.template_config import TemplateConfig
from resource_management.core.resources.system import Directory, Execute, File, Link
from resource_management.core.source import StaticFile, Template, InlineTemplate
from resource_management.libraries.functions import format
from resource_management.libraries.functions.stack_features import check_stack_feature
from resource_management.libraries.functions import StackFeature
from resource_management.libraries.functions import Direction

from resource_management.core.logger import Logger


def RangerAuditLoader(upgrade_type=None):
     import params

     # if params.security_enabled:
     #      pass

     File(format("{rangerauditloader_service_dir}/conf/application.properties"),
          owner=params.service_user,
          group=params.service_group,
          content=InlineTemplate(params.rangerauditloader_application_properties)
          )
     File("{0}/krb5.conf".format(params.utools_rootdir),
     owner=params.service_user,
     group=params.service_group,
     content=InlineTemplate(params.kerberos_krb5_conf)
     )
     Directory([params.rangerauditloader_pid_dir],action="delete")
     Directory([params.rangerauditloader_pid_dir],
               mode=0755,
               cd_access='a',
               owner=params.service_user,
               group=params.service_group,
               create_parents=True
     ) 

