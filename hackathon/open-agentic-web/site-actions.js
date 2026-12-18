import { actionDefinitions } from "./actions-core.js";

export function registerActions(actions) {
  for (const definition of actionDefinitions(false)) actions.register(definition);
}
