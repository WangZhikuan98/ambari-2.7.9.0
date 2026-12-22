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
      "name": "ozone.om.ratis.enable",
      "displayName": "ozone.om.ratis.enable",
      "description": "ozone.om.ratis.enable.",
      "isReconfigurable": false,
      "recommendedValue": true,
      "value": true,
      "displayType": "checkbox",
      "category": "OZONE",
      "filename": "ozone-site",
      "serviceName": 'MISC'
    },
       {
         "name": "ozone.om.service.ids",
         "displayName": "ozone.om.service.ids",
         "description": "Comma-separated list of OM service Ids. This property allows the client to figure out quorum of OzoneManager address..",
         "isReconfigurable": false,
         "recommendedValue": "omServiceIdDefault",
         "value": "omServiceIdDefault",
         "category": "OZONE",
         "filename": "ozone-site",
         "serviceName": 'MISC'
       },
       {
         "name": "ozone.om.internal.service.id",
         "displayName": "ozone.om.internal.service.id",
         "description": "  Service ID of the Ozone Manager. If this is not set fall back to  ozone.om.service.ids to find the service ID it belongs to.",
         "isReconfigurable": false,
         "recommendedValue": "omServiceIdDefault",
         "value": "omServiceIdDefault",
         "category": "OZONE",
         "filename": "ozone-site",
         "serviceName": 'MISC'
       },
       {
         "name": "ozone.om.nodes.${ozone.om.service.ids}",
         "displayName": "ozone.om.nodes.${ozone.om.service.ids}",
         "isReconfigurable": false,
         "recommendedValue": "om1,om2,om3",
         "isOverridable": false,
         "value": "om1,om2,om3",
         "category": "OZONE",
         "filename": "ozone-site",
         serviceName: 'MISC'
       }, 
       {
         "name": "ozone.om.address.${ozone.om.service.ids}.om1",
         "displayName": "ozone.om.address.${ozone.om.service.ids}.om1",
         "isReconfigurable": false,
         "recommendedValue": "",
         "isOverridable": false,
         "value": "",
         "category": "OZONE",
         "filename": "ozone-site",
         serviceName: 'MISC'
       },       
       {
         "name": "ozone.om.address.${ozone.om.service.ids}.om2",
         "displayName": "ozone.om.address.${ozone.om.service.ids}.om2",
         "isReconfigurable": false,
         "recommendedValue": "",
         "isOverridable": false,
         "value": "",
         "category": "OZONE",
         "filename": "ozone-site",
         serviceName: 'MISC'
       }, 
       {
         "name": "ozone.om.address.${ozone.om.service.ids}.om3",
         "displayName": "ozone.om.address.${ozone.om.service.ids}.om3",
         "isReconfigurable": false,
         "recommendedValue": "",
         "isOverridable": false,
         "value": "",
         "category": "OZONE",
         "filename": "ozone-site",
         serviceName: 'MISC'
       }      
     ]
   }
 };
 