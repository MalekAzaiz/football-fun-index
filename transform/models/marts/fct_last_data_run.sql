-- One row: when this build started, in UTC. In the cloud, a build goes online only if it passed.
select cast('{{ run_started_at.strftime("%Y-%m-%d %H:%M:%S") }}' as timestamp) as started_at_utc
