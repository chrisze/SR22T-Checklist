'use strict';
require('./test-a').run();
require('./test-b').run();
require('./test-c').run();
require('./test-d').run();
require('./test-e').run();
process.exit(require('./harness').summary() ? 1 : 0);
