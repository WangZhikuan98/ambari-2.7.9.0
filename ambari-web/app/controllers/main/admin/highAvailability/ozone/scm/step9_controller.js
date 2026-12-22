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

App.OzoneScmHighAvailabilityWizardStep9Controller = App.HighAvailabilityProgressPageController.extend(App.WizardEnableDone, {

  name:"ozoneScmHighAvailabilityWizardStep9Controller",

  // commands: ['installAnotherTwoScms','reconfigureOzone', "excuteCurrentScmHaCommand","excuteNewScmsHaCommand",'stopOzone', 'startOzone'],
  commands: ['reconfigureOzone', 'installAnotherTwoScms',"excuteCurrentScmHaCommand","excuteNewScm2HaCommand","excuteNewScm3HaCommand"],
  tasksMessagesPrefix: 'admin.ozone_scm_highAvailability.wizard.step',

  ozoneServiceName: "OZONE",
  ozoneSCMComponentName: "OZONE_SCM",
  ozoneCurrentScmHost: null,
  ozoneScmAllHosts: null,
 
  // hbaseSiteTag: "",
  // accumuloSiteTag: "",
  // hawqSiteTag: "",
  // secondNameNodeHost: "",
  ozoneNewScmHosts: null,

  initializeTasks: function () {
    this._super();
    var tasksToRemove = [];

    var scmNewHostnames = this.get('content.masterComponentHosts').filterProperty('component', 'OZONE_SCM').filterProperty('isInstalled', false).mapProperty('hostName');
    console.info("---" + scmNewHostnames + "---");
    this.set('ozoneNewScmHosts', scmNewHostnames);

    var scmCurrentHostnames = this.get('content.masterComponentHosts').filterProperty('component', 'OZONE_SCM').filterProperty('isInstalled', true).mapProperty('hostName');
    console.info("---" + scmCurrentHostnames + "---");
    this.set('ozoneCurrentScmHost', scmCurrentHostnames);

    var ozoneScmAllHostNames = this.get('content.masterComponentHosts').filterProperty('component', 'OZONE_SCM').mapProperty('hostName');
    console.info("---" + ozoneScmAllHostNames + "---");
    this.set('ozoneScmAllHosts', ozoneScmAllHostNames);

    this.removeTasks(tasksToRemove);
  },

 

  excuteCurrentScmHaCommand: function () {
    App.ajax.send({
      name : 'service.item.executeCustomCommand',
      sender: this,
      data : {
        command : "HA",
        context : Em.I18n.t('admin.ozone_scm_highAvailability.wizard.step9.currentScmHaCommand.context'),
        hosts : this.get('ozoneCurrentScmHost').join(","),
        serviceName : this.ozoneServiceName,
        componentName : this.ozoneSCMComponentName
      },
      success: 'startPolling',
      error: 'onTaskError'
    });
  },

  excuteNewScmsHaCommand: function () {
    // App.ajax.send({
    //   name : 'service.item.executeCustomCommand',
    //   sender: this,
    //   data : {
    //     command : "HA",
    //     context : Em.I18n.t('admin.ozone_scm_highAvailability.wizard.step9.newsScmsHaCommand.context'),
    //     hosts : this.get('ozoneNewScmHosts').join(","),
    //     serviceName : this.ozoneServiceName,
    //     componentName : this.ozoneSCMComponentName
    //   },
    //   success: 'startPolling',
    //   error: 'onTaskError'
    // });
    this.excuteNewScm2HaCommand();
    this.excuteNewScm3HaCommand();
 
    this.star


  },

  excuteNewScm2HaCommand: function () {
    App.ajax.send({
      name : 'service.item.executeCustomCommand',
      sender: this,
      data : {
        command : "HA",
        context : Em.I18n.t('admin.ozone_scm_highAvailability.wizard.step9.newsScmsHaCommand.context'),
        hosts : this.get('ozoneNewScmHosts').get(0),
        serviceName : this.ozoneServiceName,
        componentName : this.ozoneSCMComponentName
      },
      success: 'startPolling',
      error: 'onTaskError'
    });
  },

  excuteNewScm3HaCommand: function () {
    App.ajax.send({
      name : 'service.item.executeCustomCommand',
      sender: this,
      data : {
        command : "HA",
        context : Em.I18n.t('admin.ozone_scm_highAvailability.wizard.step9.newsScmsHaCommand.context'),
        hosts : this.get('ozoneNewScmHosts').get(1),
        serviceName : this.ozoneServiceName,
        componentName : this.ozoneSCMComponentName
      },
      success: 'startPolling',
      error: 'onTaskError'
    });
  },

  installAnotherTwoScms: function () {
    var hostNames = this.get('ozoneNewScmHosts');
    console.info("--installAnotherTwoScms-" + hostNames + "---");
    this.createInstallComponentTask('OZONE_SCM', hostNames, "OZONE"); 
  },
 
  startAnotherTwoScms: function () {
    var hostNames = this.get('ozoneNewScmHosts');
    console.info("--startAnotherTwoScms-" + hostNames + "---");
    this.updateComponent('OZONE_SCM', hostNames, "OZONE", "Start");
  },


  reconfigureOzone: function () {
    var data = this.get('content.serviceConfigProperties');
    // if (App.get('isKerberosEnabled')) {
    //   this.reconfigureSecureHDFS();
    // } else {
      this.updateConfigProperties(data);
    // }
  },

  /**
   * Update service configurations
   * @param {Object} data - config object to update
   */
  updateConfigProperties: function(data) {
    var siteNames = ['ozone-site'];
    var note = Em.I18n.t('admin.ozone_scm_highAvailability.step9.save.configuration.note').format(App.format.role('OZONE_SCM', false));
    var configData = this.reconfigureSites(siteNames, data, note);
    return App.ajax.send({
      name: 'common.service.configurations',
      sender: this,
      data: {
        desired_config: configData
      },
      error: 'onTaskError',
      success: 'saveConfigTag'
    });
  },

 
  

  
  saveConfigTag: function () {
    App.clusterStatus.setClusterStatus({
      clusterName: this.get('content.cluster.name'),
      clusterState: 'OZONE_SCM_HIGH_AVAILABILITY_DEPLOY',
      wizardControllerName: this.get('content.controllerName'),
      localdb: App.db.data
    });
    this.onTaskCompleted();
  },

  startAllServices: function () {
    this.startServices(false);
  },

  stopOzone: function () {
    this.stopServices(["OZONE"], true);
  },

  startOzone: function () {
    this.startServices(["OZONE"], true);
  },

});
