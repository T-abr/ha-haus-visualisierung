#!/usr/bin/env bash
# Entscheidet nach einem Push auf main, ob der Workflow noch einmal laufen muss. Ausgabe: noetig=ja|nein (GITHUB_OUTPUT).
# „nein“ nur, wenn der Code genau dem Stand des gemergten Pull Requests entspricht und dessen Lauf desselben
# Workflows grün ist. Läuft er noch, wird auf sein Ergebnis gewartet. In allen anderen Fällen (Code weicht ab, z. B.
# nach mehreren Merges, Lauf rot/abgebrochen/nicht gefunden, Abfrage gescheitert) wird getestet.
# Braucht GH_TOKEN (Rechte: contents, pull-requests, actions lesen). Aufruf: lauf_noetig.sh [Commit]
set -uo pipefail

SHA="${1:-$GITHUB_SHA}"
API="repos/$GITHUB_REPOSITORY"
# aus „besitzer/repo/.github/workflows/tests.yml@refs/heads/main“ den Pfad der Workflow-Datei
DATEI="${GITHUB_WORKFLOW_REF%@*}"
DATEI="${DATEI#"$GITHUB_REPOSITORY"/}"

fertig() {
  echo "noetig=$1 ($2)"
  echo "noetig=$1" >> "${GITHUB_OUTPUT:-/dev/null}"
  [ -z "${GITHUB_STEP_SUMMARY:-}" ] || echo "$2" >> "$GITHUB_STEP_SUMMARY"
  exit 0
}

KOPF=$(gh api "$API/commits/$SHA/pulls" \
  --jq "[.[] | select(.merge_commit_sha == \"$SHA\")][0].head.sha // empty") || fertig ja "Pull Request nicht abrufbar"
[ -n "$KOPF" ] || fertig ja "Kein Pull Request zu diesem Commit"

BAUM_MAIN=$(gh api "$API/git/commits/$SHA" --jq .tree.sha) || fertig ja "Stand von main nicht abrufbar"
BAUM_PR=$(gh api "$API/git/commits/$KOPF" --jq .tree.sha) || fertig ja "Stand des Pull Requests nicht abrufbar"
[ "$BAUM_MAIN" = "$BAUM_PR" ] || fertig ja "Code auf main weicht vom Pull Request ab"

# höchstens 30 Minuten warten, bis der Lauf am Pull Request fertig ist
for _ in $(seq 60); do
  LAUF=$(gh api "$API/actions/runs?head_sha=$KOPF&event=pull_request&per_page=100" \
    --jq "[.workflow_runs[] | select(.path == \"$DATEI\")][0] | \"\(.status) \(.conclusion) \(.html_url)\"") \
    || fertig ja "Läufe nicht abrufbar"
  read -r STATUS ERGEBNIS ADRESSE <<< "$LAUF"
  case "$STATUS" in
    completed)
      [ "$ERGEBNIS" = "success" ] && fertig nein "Gleicher Code schon am Pull Request geprüft: $ADRESSE"
      fertig ja "Lauf am Pull Request nicht grün ($ERGEBNIS): $ADRESSE" ;;
    null) fertig ja "Kein Lauf am Pull Request" ;;
  esac
  echo "Lauf am Pull Request noch nicht fertig ($STATUS), warte …"
  sleep 30
done
fertig ja "Lauf am Pull Request nach 30 Minuten nicht fertig"
