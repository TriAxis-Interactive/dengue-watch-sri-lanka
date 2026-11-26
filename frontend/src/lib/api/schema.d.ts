/**
 * This file is auto-generated from ../backend/openapi.json via:
 *   npm run generate:api-types
 */
export interface paths {
  "/health/live": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["liveness_health_live_get"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/health/ready": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["readiness_health_ready_get"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
  "/api/v1/system/info": {
    parameters: {
      query?: never;
      header?: never;
      path?: never;
      cookie?: never;
    };
    get: operations["platform_info_api_v1_system_info_get"];
    put?: never;
    post?: never;
    delete?: never;
    options?: never;
    head?: never;
    patch?: never;
    trace?: never;
  };
}

export interface components {
  schemas: {
    DependencyCheck: {
      healthy: boolean;
      detail: string;
    };
    FeatureFlagsDTO: {
      ai_breeding_finder: boolean;
      forecasting: boolean;
    };
    LivenessResponse: {
      status: "ok";
      service: string;
      version: string;
    };
    PlatformInfoResponse: {
      name: string;
      version: string;
      environment: string;
      timezone: string;
      supported_locales: ("si" | "ta" | "en")[];
      features: components["schemas"]["FeatureFlagsDTO"];
    };
    ReadinessResponse: {
      status: "ready" | "degraded";
      checks: {
        [key: string]: components["schemas"]["DependencyCheck"];
      };
    };
  };
}

export interface operations {
  liveness_health_live_get: {
    responses: {
      200: {
        content: {
          "application/json": components["schemas"]["LivenessResponse"];
        };
      };
    };
  };
  readiness_health_ready_get: {
    responses: {
      200: {
        content: {
          "application/json": components["schemas"]["ReadinessResponse"];
        };
      };
    };
  };
  platform_info_api_v1_system_info_get: {
    responses: {
      200: {
        content: {
          "application/json": components["schemas"]["PlatformInfoResponse"];
        };
      };
    };
  };
}
