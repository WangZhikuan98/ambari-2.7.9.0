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
package org.apache.ambari.metrics.webapp;

import java.util.HashMap;
import java.util.Map;

import com.sun.jersey.api.container.filter.GZIPContentEncodingFilter;
import com.sun.jersey.api.core.ResourceConfig;
import com.sun.jersey.core.util.FeaturesAndProperties;
import com.sun.jersey.spi.container.servlet.ServletContainer;

import org.apache.ambari.metrics.core.timeline.TimelineMetricStore;
import org.apache.hadoop.yarn.webapp.DefaultWrapperServlet;
import org.apache.hadoop.yarn.webapp.GenericExceptionHandler;
import org.apache.hadoop.yarn.webapp.WebApp;
import org.apache.hadoop.yarn.webapp.YarnJacksonJaxbJsonProvider;
import org.apache.hadoop.yarn.webapp.YarnWebParams;

public class AMSWebApp extends WebApp implements YarnWebParams {

  /**
   * JAX-RS path prefix passed to {@code WebApps.$for("timeline", null, null, "ws")} in
   * {@link org.apache.ambari.metrics.AMSApplicationServer}; must stay in sync if that changes.
   */
  private static final String WS_PATH_PREFIX = "ws";

  private final TimelineMetricStore timelineMetricStore;

  public AMSWebApp(TimelineMetricStore timelineMetricStore) {
    this.timelineMetricStore = timelineMetricStore;
  }

  /**
   * Same as {@link WebApp#configureWebAppServlets()} plus Jersey {@code DisableWADL} so
   * {@code /application.wadl} is not served (API surface information disclosure).
   */
  @Override
  protected void configureWebAppServlets() {
    String regex = "(?!/" + WS_PATH_PREFIX + ")";
    serveRegex(regex).with(DefaultWrapperServlet.class);

    Map<String, String> params = new HashMap<>();
    params.put(ResourceConfig.FEATURE_IMPLICIT_VIEWABLES, "true");
    params.put(ServletContainer.FEATURE_FILTER_FORWARD_ON_404, "true");
    params.put(FeaturesAndProperties.FEATURE_XMLROOTELEMENT_PROCESSING, "true");
    params.put(ResourceConfig.PROPERTY_CONTAINER_REQUEST_FILTERS,
        GZIPContentEncodingFilter.class.getName());
    params.put(ResourceConfig.PROPERTY_CONTAINER_RESPONSE_FILTERS,
        GZIPContentEncodingFilter.class.getName());
    params.put("com.sun.jersey.config.feature.DisableWADL", "true");
    filter("/*").through(getWebAppFilterClass(), params);
  }

  @Override
  public void setup() {
    bind(YarnJacksonJaxbJsonProvider.class);
    bind(TimelineWebServices.class);
    bind(GenericExceptionHandler.class);
    bind(TimelineMetricStore.class).toInstance(timelineMetricStore);
    route("/", AMSController.class);
  }
}
