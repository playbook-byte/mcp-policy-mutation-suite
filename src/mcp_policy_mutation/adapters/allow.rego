package playbook

import rego.v1

# This independently expressed finite policy matches the supported local profile.
# It never calls http.send, reads files, evaluates supplied Rego or writes data.
default allowed(_) := false

token_allowed(tokens, token) if token in tokens
token_allowed(tokens, _) if "*" in tokens

approval_allowed(policy, _) if not policy.require_approval
approval_allowed(_, request) if request.approved

allowed(request) if {
    policy := input.policy
    not request.tool in policy.deny_tools
    not "*" in policy.deny_tools
    token_allowed(policy.allow_tools, request.tool)
    token_allowed(policy.roles, request.role)
    token_allowed(policy.resources, request.resource)
    request.calls >= 0
    request.calls <= policy.max_calls
    approval_allowed(policy, request)
}

decisions := {request.id: allowed(request) | request := input.cases[_]}
