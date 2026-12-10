import { actionDefinitions } from "../actions-core.js";

// These actions are read-only and expose only synthetic public examples or screening
// of text supplied by the caller. No account data or private context is shared.
export function registerActions(actions) {
  for (const definition of actionDefinitions(true)) actions.register(definition);
}
