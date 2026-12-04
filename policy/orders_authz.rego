package orders_authz

import rego.v1

default allow := false

trusted_principal := object.get(input, "principal", null)
access_request := object.get(input, "request", {})

known_principal if {
    trusted_principal != null
    trusted_principal.principal_id == object.get(access_request, "principal_id", null)
}

valid_region if {
    trusted_principal.region in {"NORTH", "CENTRAL", "SOUTH"}
    trusted_principal.region == object.get(access_request, "region", null)
}

reason := "UNKNOWN_PRINCIPAL" if {
    not known_principal
} else := "ROLE_DENIED" if {
    object.get(trusted_principal, "role", "") != "agent"
} else := "ACTION_DENIED" if {
    object.get(access_request, "action", "") != "read"
} else := "RESOURCE_DENIED" if {
    object.get(access_request, "resource", "") != "orders_agent"
} else := "REGION_DENIED" if {
    not valid_region
} else := "ALLOW_REGION"

allow if reason == "ALLOW_REGION"
region := trusted_principal.region if allow
