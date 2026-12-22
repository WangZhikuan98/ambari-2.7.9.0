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

 module.exports = App.WizardRoute.extend({
   route: '/highAvailability/Ozone/Om/enable',
 
   breadcrumbs: {
     label: Em.I18n.t('admin.ozone_om_highAvailability.wizard.header')
   },
 
   enter: function (router) {
     var ozoneOmHighAvailabilityWizardController = router.get('ozoneOmHighAvailabilityWizardController');
     ozoneOmHighAvailabilityWizardController.dataLoading().done(function () {
         App.router.get('updateController').set('isWorking', false);
         var popup = App.ModalPopup.show({
           classNames: ['wizard-modal-wrapper'],
           modalDialogClasses: ['modal-xlg'],
           header: Em.I18n.t('admin.ozone_om_highAvailability.wizard.header'),
           bodyClass: App.OzoneOmHighAvailabilityWizardView.extend({
             controller: ozoneOmHighAvailabilityWizardController
           }),
           primary: Em.I18n.t('form.cancel'),
           showFooter: false,
           secondary: null,
           hideCloseButton: function () {
             var currStep = App.router.get('ozoneOmHighAvailabilityWizardController.currentStep');
             switch (currStep) {
               case "5" :
               case "7" :
               case "9" :
                 if (App.supports.autoRollbackHA) {
                   this.set('showCloseButton', false);
                 } else {
                   this.set('showCloseButton', true);
                 }
                 break;
               default :
                 this.set('showCloseButton', true);
             }
           }.observes('App.router.ozoneOmHighAvailabilityWizardController.currentStep'),

          onClose: function () {
            var ozoneOmHighAvailabilityWizardController = router.get('ozoneOmHighAvailabilityWizardController'),
                currStep = ozoneOmHighAvailabilityWizardController.get('currentStep');
            if (parseInt(currStep) === 4) {
              App.showConfirmationPopup(function () {
                ozoneOmHighAvailabilityWizardController.resetOnClose(ozoneOmHighAvailabilityWizardController, 'main.services.index');
              }, Em.I18n.t('admin.ozone_om_highAvailability.closePopup'));
            } else {
              ozoneOmHighAvailabilityWizardController.resetOnClose(ozoneOmHighAvailabilityWizardController, 'main.services.index');
            }
          },

           didInsertElement: function () {
             this._super();
             this.fitHeight();
           }
         });
         ozoneOmHighAvailabilityWizardController.set('popup', popup);
         var currentClusterStatus = App.clusterStatus.get('value');
         if (currentClusterStatus) {
           switch (currentClusterStatus.clusterState) {
             case 'OZONE_OM_HIGH_AVAILABILITY_DEPLOY' :
               ozoneOmHighAvailabilityWizardController.setCurrentStep(currentClusterStatus.localdb.HighAvailabilityWizard.currentStep);
               break;
             default:
               var currStep = App.router.get('ozoneOmHighAvailabilityWizardController.currentStep');
               ozoneOmHighAvailabilityWizardController.setCurrentStep(currStep);
               break;
           }
         }
       Em.run.next(function () {
         App.router.get('wizardWatcherController').setUser(ozoneOmHighAvailabilityWizardController.get('name'));
         router.transitionTo('step' + ozoneOmHighAvailabilityWizardController.get('currentStep'));
       });
     });
   },
 
   step1: Em.Route.extend({
     route: '/step1',
     connectOutlets: function (router) {
       var controller = router.get('ozoneOmHighAvailabilityWizardController'),
         highAvailabilityWizardStep1Controller = router.get('ozoneOmHighAvailabilityWizardStep1Controller');
         controller.saveNameServiceId("omServiceIdDefault");
       controller.dataLoading().done(function () {
         controller.setCurrentStep('1');
        //  highAvailabilityWizardStep1Controller.setHawqInstalled();
         controller.loadAllPriorSteps().done(function () {
           controller.connectOutlet('ozoneOmHighAvailabilityWizardStep1', controller.get('content'));
         });
       })
     },
     unroutePath: function () {
       return false;
     },
     next: function (router) {
       var controller = router.get('ozoneOmHighAvailabilityWizardController');
       controller.saveNameServiceId(router.get('ozoneOmHighAvailabilityWizardStep1Controller.content.nameServiceId'));
       controller.saveNameServiceId("omServiceIdDefault"); //TODO: tempary set fix value
       controller.clearMasterComponentHosts();
       router.transitionTo('step2');
     }
   }),
 
   step2: Em.Route.extend({
     route: '/step2',
     connectOutlets: function (router) {
       var controller = router.get('ozoneOmHighAvailabilityWizardController');
       controller.dataLoading().done(function () {
         controller.setCurrentStep('2');
         controller.loadAllPriorSteps().done(function () {
           controller.connectOutlet('ozoneOmHighAvailabilityWizardStep2', controller.get('content'));
         });
       });
     },
     unroutePath: function () {
       return false;
     },
     next: function (router) {
       var controller = router.get('ozoneOmHighAvailabilityWizardController');
       var ozoneOmhighAvailabilityWizardStep2Controller = router.get('ozoneOmHighAvailabilityWizardStep2Controller');
       var addOM1 = ozoneOmhighAvailabilityWizardStep2Controller.get('selectedServicesMasters').filterProperty('component_name', 'OZONE_OM').findProperty('isInstalled', false).get('selectedHost');
       var addOM2 = ozoneOmhighAvailabilityWizardStep2Controller.get('selectedServicesMasters').findProperty('component_name','OZONE_OM').get('selectedHost');
      //暂时不考虑rollback
      //  if(addNN){
      //    App.db.setRollBackHighAvailabilityWizardAddNNHost(addNN);
      //  }
      //  if(sNN){
      //    App.db.setRollBackHighAvailabilityWizardSNNHost(sNN);
      //  }
 
      //此处有疑问
       controller.saveMasterComponentHosts(ozoneOmhighAvailabilityWizardStep2Controller);
       controller.get('content').set('serviceConfigProperties', null);
       controller.setDBProperty('serviceConfigProperties', null);
       router.transitionTo('step3');
     },
     back: function (router) {
       router.transitionTo('step1');
     }
   }),
 
   step3: Em.Route.extend({
     route: '/step3',
     connectOutlets: function (router) {
       var controller = router.get('ozoneOmHighAvailabilityWizardController');
       controller.dataLoading().done(function () {
         controller.setCurrentStep('3');
         controller.loadAllPriorSteps().done(function () {
           controller.connectOutlet('ozoneOmHighAvailabilityWizardStep3', controller.get('content'));
         });
       });
     },
     unroutePath: function () {
       return false;
     },
     next: function (router) {
       App.set('router.nextBtnClickInProgress', true);
       var controller = router.get('ozoneOmHighAvailabilityWizardController');
       var stepController = router.get('ozoneOmHighAvailabilityWizardStep3Controller');
       controller.saveServiceConfigProperties(stepController);
       controller.saveConfigTag(stepController.get("ozoneSiteTag"));
      //  controller.saveConfigTag(stepController.get("coreSiteTag"));
      //  if (App.Service.find().someProperty('serviceName', 'HBASE')) {
      //    controller.saveConfigTag(stepController.get("hbaseSiteTag"));
      //  }
      //  if (App.Service.find().someProperty('serviceName', 'RANGER')) {
      //    controller.saveConfigTag(stepController.get("rangerEnvTag"));
      //  }
       App.set('router.nextBtnClickInProgress', false);
       router.transitionTo('step9');
      //  router.transitionTo('step4');
     },
     back: Em.Router.transitionTo('step2')
   }),
 
   
   step9: Em.Route.extend({
     route: '/step9',
     connectOutlets: function (router) {
       var controller = router.get('ozoneOmHighAvailabilityWizardController');
       controller.dataLoading().done(function () {
         controller.setCurrentStep('9');
         controller.setLowerStepsDisable(9);
         controller.loadAllPriorSteps().done(function () {
           controller.connectOutlet('ozoneOmHighAvailabilityWizardStep9', controller.get('content'));
         });
       })
     },
     unroutePath: function () {
       return false;
     },
     next: function (router) {
       var proceed = function() {
         var controller = router.get('ozoneOmHighAvailabilityWizardController');
         controller.clearTasksData();
         controller.resetOnClose(controller, 'main.services.index');
       };
      //  if (App.Service.find().someProperty('serviceName', 'HAWQ')) {
      //    App.showAlertPopup(
      //        Em.I18n.t('admin.highAvailability.wizard.step9.hawq.confirmPopup.header'),
      //        Em.I18n.t('admin.highAvailability.wizard.step9.hawq.confirmPopup.body'),
      //        proceed);
      //  }
      //  else {
         proceed();
      //  }
     }
   })
 
 });
 