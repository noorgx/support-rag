#!/usr/bin/env sh
# Downloads the 7 GitLab documentation sections used as the help center (CC BY-SA 4.0) into data/docs.
set -e
mkdir -p "$(dirname "$0")/../data/raw" "$(dirname "$0")/../data/docs" && cd "$(dirname "$0")/../data"
for p in doc/user/profile doc/user/project/merge_requests doc/user/project/issues doc/user/ssh.md doc/ci/quick_start doc/user/project/repository/branches doc/user/project/members; do
  n=$(echo "$p" | tr / _)
  curl -sfL --retry 3 -o "raw/$n.tar.gz" "https://gitlab.com/gitlab-org/gitlab/-/archive/master/gitlab-master.tar.gz?path=$p"
  tar -xzf "raw/$n.tar.gz" -C docs --wildcards '*.md'
done
find docs -name '*.md' | wc -l
