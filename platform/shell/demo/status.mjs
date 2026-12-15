// App status entry module, injected into every page by build-offline.mjs.
import './state.mjs';
import {mountAppStatus} from './offline.mjs';
import {shell} from './shell.config.mjs';
mountAppStatus(shell.appStatus);
