// Pure decision engine. Inputs are observations, never commands.
let x = json(ARGV[0]);
if (type(x) != 'object') die('invalid observation');
let dns = {
    timeout: 'timeout', unreachable: 'network', refused: 'refused',
    servfail: 'resolver-failure', upstream_refused: 'upstream-refused',
    policy_block: 'filtered', answer: 'healthy'
};
let backoff = [1, 2, 4, 8, 16, 32];
let attempt = x.attempt;
let retry = x.link == 'lost' && type(attempt) == 'int' && attempt >= 0 && attempt < length(backoff);
let shaping = x.device == 'eth1' && x.mode == 'router' && x.offload === false &&
    type(x.kbit) == 'int' && x.kbit >= 64 && x.kbit <= 10000000;
let profile = {
    dns: dns[x.dns] ?? 'unknown', bypass_filter: false,
    next_retry_seconds: retry ? backoff[attempt] : null,
    exhausted: x.link == 'lost' && type(attempt) == 'int' && attempt >= length(backoff),
    cake_kbit: shaping ? x.kbit : null, radio: null, flash_allowed: false
};
print(sprintf('%J\n', profile));
