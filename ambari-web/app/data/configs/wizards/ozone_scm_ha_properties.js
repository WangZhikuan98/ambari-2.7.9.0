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

 module.exports =
 {
   "haConfig": {
     serviceName: 'MISC',
     displayName: 'MISC',
     configCategories: [
       App.ServiceConfigCategory.create({ name: 'OZONE', displayName: 'OZONE'})
     ],
     sites: ['ozone-site'],
     configs: [
     /**********************************************OZONE***************************************/
     {
      "name": "ozone.scm.ratis.enable",
      "displayName": "ozone.scm.ratis.enable",
      "description": "ozone.scm.ratis.enable.",
      "isReconfigurable": false,
      "recommendedValue": true,
      "value": true,
      "displayType": "checkbox",
      "category": "OZONE",
      "filename": "ozone-site",
      "serviceName": 'MISC'
    },
       {
         "name": "ozone.scm.service.ids",
         "displayName": "ozone.scm.service.ids",
         "description": "Comma-separated list of scm.",
         "isReconfigurable": false,
         "recommendedValue": "ozoneSCMCluster",
         "value": "ozoneSCMCluster",
         "category": "OZONE",
         "filename": "ozone-site",
         "serviceName": 'MISC'
       },
       {
         "name": "ozone.scm.default.service.id",
         "displayName": "ozone.scm.default.service.id",
         "description": " Comma-separated list of SCM service Ids. This property allows the client to figure out quorum of OzoneManager address.",
         "isReconfigurable": false,
         "recommendedValue": "ozoneSCMCluster",
         "value": "ozoneSCMCluster",
         "category": "OZONE",
         "filename": "ozone-site",
         "serviceName": 'MISC'
       },
       {
         "name": "ozone.scm.nodes.${ozone.scm.service.ids}",
         "displayName": "ozone.scm.nodes.${ozone.scm.service.ids}",
         "isReconfigurable": false,
         "recommendedValue": "scm1,scm2,scm3",
         "isOverridable": false,
         "value": "scm1,scm2,scm3",
         "category": "OZONE",
         "filename": "ozone-site",
         serviceName: 'MISC'
       },
 
       {
         "name": "ozone.scm.address.${ozone.scm.service.ids}.scm1",
         "displayName": "ozone.scm.address.${ozone.scm.service.ids}.scm1",
         "isReconfigurable": false,
         "recommendedValue": "",
         "isOverridable": false,
         "value": "",
         "category": "OZONE",
         "filename": "ozone-site",
         serviceName: 'MISC'
       },
       
       {
         "name": "ozone.scm.address.${ozone.scm.service.ids}.scm2",
         "displayName": "ozone.scm.address.${ozone.scm.service.ids}.scm2",
         "isReconfigurable": false,
         "recommendedValue": "",
         "isOverridable": false,
         "value": "",
         "category": "OZONE",
         "filename": "ozone-site",
         serviceName: 'MISC'
       },
 
       {
         "name": "ozone.scm.address.${ozone.scm.service.ids}.scm3",
         "displayName": "ozone.scm.address.${ozone.scm.service.ids}.scm3",
         "isReconfigurable": false,
         "recommendedValue": "",
         "isOverridable": false,
         "value": "",
         "category": "OZONE",
         "filename": "ozone-site",
         serviceName: 'MISC'
       } ,
 
       {
         "name": "ozone.scm.primordial.node.id",
         "displayName": "ozone.scm.primordial.node.id",
         "isReconfigurable": false,
         "recommendedValue": "",
         "isOverridable": false,
         "value": "scm1",
         "category": "OZONE",
         "filename": "ozone-site",
         serviceName: 'MISC'
       } ,
 
       {
         "name": "ozone.scm.ha.ratis.storage.dir",
         "displayName": "ozone.scm.ha.ratis.storage.dir",
         "isReconfigurable": true,
         "recommendedValue": "/ozone/scm-ha/ratis/storage",
         "isOverridable": true,
         "value": "/ozone/scm-ha/ratis/storage",
         "category": "OZONE",
         "filename": "ozone-site",
         serviceName: 'MISC'
       } ,
 
       {
         "name": "ozone.scm.ha.ratis.snapshot.dir",
         "displayName": "ozone.scm.ha.ratis.snapshot.dir",
         "isReconfigurable": true,
         "recommendedValue": "/ozone/scm-ha/ratis/snapshot",
         "isOverridable": true,
         "value": "/ozone/scm-ha/ratis/snapshot",
         "category": "OZONE",
         "filename": "ozone-site",
         serviceName: 'MISC'
       }      
     ]
   }
 };
 