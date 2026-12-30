. /private/tmp/claude-501/estudo-cursos/env.sh; cd /Users/saymoncastro/Projetos/processo_seletivo/.claude/worktrees/agent-ad941cd071bfea5fd/backend
dropdb --if-exists ps_estudo_cursos; createdb ps_estudo_cursos; uv run python manage.py migrate -v0; uv run python manage.py semear_unidades; uv run python manage.py shell -v0 -c "exec(open('/private/tmp/claude-501/estudo-cursos/raizes.py',encoding='utf-8').read(), globals())"
uv run python manage.py shell -v0 -c "exec(open('/private/tmp/claude-501/estudo-cursos/semear.py',encoding='utf-8').read(), globals())"
