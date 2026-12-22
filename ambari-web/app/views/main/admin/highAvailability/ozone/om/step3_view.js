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

 App.OzoneOmHighAvailabilityWizardStep3View = Em.View.extend({
 
   templateName: require('templates/main/admin/highAvailability/ozone/om/step3'),
   didInsertElement: function () {
     this.get('controller').loadStep();
   },
   curNameNode: function () {
     return this.get('controller.content.masterComponentHosts').filterProperty('component', 'OZONE_OM').findProperty('isInstalled', true).hostName;
   }.property('controller.content.masterComponentHosts'),
 
  
   journalNodes: Em.computed.filterBy('controller.content.masterComponentHosts', 'component', 'OZONE_OM')
  
 
 });
 