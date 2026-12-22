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

App.OzoneOmHighAvailabilityWizardStep9Controller = App.HighAvailabilityProgressPageController.extend(App.WizardEnableDone, {

  name:"ozoneOmHighAvailabilityWizardStep9Controller",

  // commands: ['installAnotherTwoOms','reconfigureOzone', "reInitCurrentOm","initAndStartNewOms",'stopOzone', 'startOzone'],
  commands: ['reconfigureOzone','installAnotherTwoOms', "reInitCurrentOm","initAndStartOm2","initAndStartOm3"],
  tasksMessagesPrefix: 'admin.ozone_om_highAvailability.wizard.step',

  ozoneServiceName: "OZONE",
  ozoneOMComponentName: "OZONE_OM",
  ozoneCurrentOmHost: null,
  ozoneOmAllHosts: null,
 
  // hbaseSiteTag: "",
  // accumuloSiteTag: "",
  // hawqSiteTag: "",
  // secondNameNodeHost: "",
  ozoneNewOmHosts: null,

  initializeTasks: function () {
    this._super();
    var tasksToRemove = [];

    var omNewHostnames = this.get('content.masterComponentHosts').filterProperty('component', 'OZONE_OM').filterProperty('isInstalled', false).mapProperty('hostName');
    console.info("---" + omNewHostnames + "---");
    this.set('ozoneNewOmHosts', omNewHostnames);

    var omCurrentHostnames = this.get('content.masterComponentHosts').filterProperty('component', 'OZONE_OM').filterProperty('isInstalled', true).mapProperty('hostName');
    console.info("---" + omCurrentHostnames + "---");
    this.set('ozoneCurrentOmHost', omCurrentHostnames);

    var ozoneOmAllHostNames = this.get('content.masterComponentHosts').filterProperty('component', 'OZONE_OM').mapProperty('hostName');
    console.info("---" + ozoneOmAllHostNames + "---");
    this.set('ozoneOmAllHosts', ozoneOmAllHostNames);

    this.removeTasks(tasksToRemove);
  },

 
 
 

  installAnotherTwoOms: function () {
    var omNewhostNames = this.get('ozoneNewOmHosts');
    console.info("--installAnotherTwoOms-" + omNewhostNames + "---");
    this.createInstallComponentTask('OZONE_OM', omNewhostNames, "OZONE"); 
  },
 
  //re init current om
  reInitCurrentOm: function () {
    var omCurrentHostname = this.get('ozoneCurrentOmHost');
    console.info("--omCurrentHostname-" + omCurrentHostname + "---");
 
    App.ajax.send({
      name : 'service.item.executeCustomCommand',
      sender: this,
      data : {
        command : "HA",
        context : Em.I18n.t('admin.ozone_om_highAvailability.wizard.step9.currentOmHaCommand.context'),
        hosts : omCurrentHostname.join(","),
        serviceName : this.ozoneServiceName,
        componentName : this.ozoneOMComponentName
      },
      success: 'startPolling',
      error: 'onTaskError'
    });
 
  },

  //init and start new oms 
  initAndStartNewOms: function () {
    // var omNewhostNames = this.get('ozoneNewOmHosts');
    // console.info("--omNewhostNames-" + omNewhostNames + "---");

 
    // App.ajax.send({
    //   name : 'service.item.executeCustomCommand',
    //   sender: this,
    //   data : {
    //     command : "HA",
    //     context : Em.I18n.t('admin.ozone_om_highAvailability.wizard.step9.newsOmsHaCommand.context'),
    //     hosts : omNewhostNames.join(","),
    //     serviceName : this.ozoneServiceName,
    //     componentName : this.ozoneOMComponentName
    //   },
    //   success: 'startPolling',
    //   error: 'onTaskError'
    // });
    initAndStartOm2();
    initAndStartOm3();
 
  },

    //init and start new oms 
    initAndStartOm2: function () {
      var omNewhostNames = this.get('ozoneNewOmHosts');
      console.info("--omNewhostNames-" + omNewhostNames + "---");
  
   
      App.ajax.send({
        name : 'service.item.executeCustomCommand',
        sender: this,
        data : {
          command : "HA",
          context : Em.I18n.t('admin.ozone_om_highAvailability.wizard.step9.newsOmsHaCommand.context'),
          hosts : omNewhostNames.get(0),
          serviceName : this.ozoneServiceName,
          componentName : this.ozoneOMComponentName
        },
        success: 'startPolling',
        error: 'onTaskError'
      });
   
    },


        //init and start new oms 
    initAndStartOm3: function () {
      var omNewhostNames = this.get('ozoneNewOmHosts');
      console.info("--omNewhostNames-" + omNewhostNames + "---");
  
   
      App.ajax.send({
        name : 'service.item.executeCustomCommand',
        sender: this,
        data : {
          command : "HA",
          context : Em.I18n.t('admin.ozone_om_highAvailability.wizard.step9.newsOmsHaCommand.context'),
          hosts : omNewhostNames.get(1),
          serviceName : this.ozoneServiceName,
          componentName : this.ozoneOMComponentName
        },
        success: 'startPolling',
        error: 'onTaskError'
      });
   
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
    var note = Em.I18n.t('admin.ozone_om_highAvailability.step4.save.configuration.note').format(App.format.role('OZONE_OM', false));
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
      clusterState: 'OZONE_OM_HIGH_AVAILABILITY_DEPLOY',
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
