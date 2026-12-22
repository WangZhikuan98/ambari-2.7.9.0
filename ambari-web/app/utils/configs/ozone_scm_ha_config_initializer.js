/**
 * Licensed to the Apache Software Foundation (ASF) under one
 * or more contributor license agreements.  See the NOTICE file
 * distributed with this work for additional information
 * regarding copyright ownership.  The ASF licenses this file
 * to you under the Apache License, Version 2.0 (the
 * "License"); you may not use this file except in compliance
 * with the License.  You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

 var App = require('app');
 require('utils/configs/ha_config_initializer_class');
 require('utils/configs/hosts_based_initializer_mixin');
 
 /**
  * @typedef {topologyLocalDB} extendedTopologyLocalDB
  * @property {string[]} installedServices list of installed service names
  */
 
 /**
  * Setting for <code>rename</code>-initializer
  * Used for configs which should be renamed
  * Replace some part if their names with <code>namespaceId</code> (provided by user on the wizard's 1st step)
  *
  * @param {string} toReplace
  * @returns {{type: string, toReplace: string}}
  */
 function getRenameWithNamespaceConfig(toReplace) {
   return {
     type: 'rename',
     toReplace: toReplace
   };
 }
 
 /**
  * Settings for <code>namespace</code>-initializer
  * Used for configs with value equal to the <code>namespaceId</code> (provided by user on the wizard's 1st step)
  * Value may be customized with prefix and suffix
  *
  * @param {string} [prefix=''] substring added before namespace in the replace
  * @param {string} [suffix=''] substring added after namespace in the replace
  * @returns {{type: string, modifier: {prefix: (string), suffix: (string)}}}
  */
 function getNamespaceConfig (prefix, suffix) {
   prefix = prefix || '';
   suffix = suffix || '';
   return {
     type: 'namespace',
     modifier: {
       prefix: prefix,
       suffix: suffix
     }
   }
 }
 
 /**
  * Settings for <code>replace_namespace</code>
  * Used for configs with values that have to be modified with replacing some part of them
  * to the <code>namespaceId</code> (provided by user on the wizard's 1st step)
  *
  * @param {string} toReplace
  * @returns {{type: string, toReplace: *}}
  */
 function getReplaceNamespaceConfig(toReplace) {
   return {
     type: 'replace_namespace',
     toReplace: toReplace
   };
 }
 
 /**
  * Initializer for configs that are updated when Ozone SCM HA-mode is activated
  *
  * @class {OzoneScmHaConfigInitializer}
  */
 App.OzoneScmHaConfigInitializer = App.HaConfigInitializerClass.create(App.HostsBasedInitializerMixin, {
 
   initializers: function () {

    // 'hbase.zookeeper.quorum': this.getHostsListComponentConfig('ZOOKEEPER_SERVER', true),
 
     return {
       'ozone.scm.nodes.${ozone.scm.service.ids}': getRenameWithNamespaceConfig('${ozone.scm.service.ids}'),
       'ozone.scm.address.${ozone.scm.service.ids}.scm1': [
         this.getHostWithPortConfig('OZONE_SCM', true, '', '', '', false),
         getRenameWithNamespaceConfig('${ozone.scm.service.ids}')
       ],
       'ozone.scm.address.${ozone.scm.service.ids}.scm2': [
        this.getHostsListSingleHostComponentConfig('OZONE_SCM', false,"0"),
        //  this.getHostWithPortConfig('OZONE_SCM', false, '', '', '', false),
         getRenameWithNamespaceConfig('${ozone.scm.service.ids}')
       ],
       'ozone.scm.address.${ozone.scm.service.ids}.scm3': [
        this.getHostsListSingleHostComponentConfig('OZONE_SCM', false,"1"),
        getRenameWithNamespaceConfig('${ozone.scm.service.ids}')
      ],
       'ozone.scm.service.ids': getNamespaceConfig(),
       'ozone.scm.default.service.id': getNamespaceConfig()
      //  "ozone.scm.primordial.node.id": this.getHostWithPortConfig('OZONE_SCM', true, '', '', '', false)
      // 'ozone.scm.ratis.enable': "true"
     };
   }.property(),
 
   uniqueInitializers: {
    //  'hbase.rootdir': '_initHbaseRootDir',
    //  'hawq_dfs_url': '_initHawqDfsUrl',
    //  'instance.volumes': '_initInstanceVolumes',
    //  'instance.volumes.replacements': '_initInstanceVolumesReplacements',
    //  'dfs.journalnode.edits.dir': '_initDfsJnEditsDir',
    //  'xasecure.audit.destination.hdfs.dir': '_initXasecureAuditDestinationHdfsDir'
   },
 
   initializerTypes: [
     {name: 'rename', method: '_initWithRename'},
     {name: 'namespace', method: '_initAsNamespace'},
     {name: 'replace_namespace', method: '_initWithNamespace'}
   ],
 
   /**
    * Initializer for configs that should be renamed
    * Some part of their names should be replaced with <code>namespaceId</code> (user input this value on the wizard's 1st step)
    * Affects both - name and displayName
    * <b>Important! It's not the same as <code>_updateInitializers</code>!</b>
    * Main diff - this initializer used for configs
    * with names that come with some "predicates" in their names. <code>_updateInitializers</code> is used to determine needed
    * config name that depends on other config values or someting else
    *
    * @param {configProperty} configProperty
    * @param {extendedTopologyLocalDB} localDB
    * @param {nnHaConfigDependencies} dependencies
    * @param {object} initializer
    * @returns {object}
    * @private
    * @method _initWithRename
    */
   _initWithRename: function (configProperty, localDB, dependencies, initializer) {
     var replaceWith = dependencies.namespaceId;
     console.info("----" + replaceWith + "----")
     var toReplace = initializer.toReplace;
     console.info("----" + toReplace + "----")
     Em.assert('`dependencies.namespaceId` should be not empty string', !!replaceWith);
     var name = Em.getWithDefault(configProperty, 'name', '');
     var displayName = Em.getWithDefault(configProperty, 'displayName', '');
     name = name.replace(toReplace, replaceWith);
     displayName = displayName.replace(toReplace, replaceWith);
     Em.setProperties(configProperty, {
       name: name,
       displayName: displayName
     });
     return configProperty;
   },
 
   /**
    * Initializer for configs wih value equal to the <code>namespaceId</code> (user input this value on the wizard's 1st step)
    * Value may be customized with prefix and suffix (see <code>initializer.modifier</code>)
    * Value-examples: 'SOME_COOL_PREFIXmy_namespaceSOME_COOL_SUFFIX', 'my_namespace'
    *
    * @param {configProperty} configProperty
    * @param {extendedTopologyLocalDB} localDB
    * @param {nnHaConfigDependencies} dependencies
    * @param {object} initializer
    * @returns {object}
    * @private
    * @method _initAsNamespace
    */
   _initAsNamespace: function (configProperty, localDB, dependencies, initializer) {
     var value = dependencies.namespaceId;
     Em.assert('`dependencies.namespaceId` should be not empty string', !!value);
     value = initializer.modifier.prefix + value + initializer.modifier.suffix;
     Em.setProperties(configProperty, {
       value: value,
       recommendedValue: value
     });
     return configProperty;
   },
 
   /**
    * Initializer for configs with value that should be modified with replacing some substring
    * to the <code>namespaceId</code> (user input this value on the wizard's 1st step)
    *
    * @param {configProperty} configProperty
    * @param {extendedTopologyLocalDB} localDB
    * @param {nnHaConfigDependencies} dependencies
    * @param {object} initializer
    * @returns {object}
    * @private
    * @method _initWithNamespace
    */
   _initWithNamespace: function (configProperty, localDB, dependencies, initializer) {
     var replaceWith = dependencies.namespaceId;
     var toReplace = initializer.toReplace;
     Em.assert('`dependencies.namespaceId` should be not empty string', !!replaceWith);
     var value = Em.get(configProperty, 'value').replace(toReplace, replaceWith);
     var recommendedValue = Em.get(configProperty, 'recommendedValue').replace(toReplace, replaceWith);
     Em.setProperties(configProperty, {
       value: value,
       recommendedValue: recommendedValue
     });
     return configProperty;
   },
 
 
   
 
 });
 