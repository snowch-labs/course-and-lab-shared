// One restart participant for this document, shared by app.mjs and status.mjs.
import {createRestartParticipant} from './restart-participant.mjs';
import {shell} from './shell.config.mjs';
export const participant = createRestartParticipant(shell.restart);
