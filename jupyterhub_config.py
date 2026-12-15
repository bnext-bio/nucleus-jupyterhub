# Copyright (c) Jupyter Development Team.
# Distributed under the terms of the Modified BSD License.

# Configuration file for JupyterHub
import os
import sys

from jupyterhub.orm import User, Group
from jupyterhub.app import JupyterHub
from dockerspawner import DockerSpawner, SystemUserSpawner

c = get_config()  # noqa: F821

# Hub Configuration
# -----------------
c.Application.log_level = os.environ.get("HUB_LOG_LEVEL", "INFO")
c.JupyterHub.log_level = os.environ.get("HUB_LOG_LEVEL", "INFO")

c.JupyterHub.hub_ip = "hub"
c.JupyterHub.hub_port = 8080

c.JupyterHub.cookie_secret_file = "/data/jupyterhub_cookie_secret"
c.JupyterHub.db_url = "sqlite:////data/jupyterhub.sqlite"

c.JupyterHub.template_paths = ["/srv/jupyterhub/templates"]
c.JupyterHub.logo_file = "/srv/venv/share/jupyterhub/static/theme/logo.png"


# Authentication
# --------------

c.JupyterHub.authenticator_class = "generic-oauth"

c.GenericOAuthenticator.client_id = os.environ["HUB_OAUTH_CLIENT_ID"]
c.GenericOAuthenticator.client_secret = os.environ["HUB_OAUTH_CLIENT_SECRET"]

c.GenericOAuthenticator.authorize_url = os.environ["HUB_OAUTH_AUTH_URL"]
c.GenericOAuthenticator.token_url = os.environ["HUB_OAUTH_TOKEN_URL"]
c.GenericOAuthenticator.userdata_url = os.environ["HUB_OAUTH_USERDATA_URL"]

c.GenericOAuthenticator.scope = ["openid", "email", "profile"]
c.GenericOAuthenticator.username_claim = "preferred_username"
c.GenericOAuthenticator.auth_state_groups_key = "oauth_user.groups"
c.GenericOAuthenticator.manage_groups = True

c.GenericOAuthenticator.allowed_users = set()
c.GenericOAuthenticator.allowed_groups = {"hub-users"}
c.GenericOAuthenticator.admin_users = set()
c.GenericOAuthenticator.admin_groups = {"hub-admins"}

if os.environ.get("HUB_AUTO_LOGIN", "0") == "1":
    c.GenericOAuthenticator.auto_login = True
    
# Spawner Configuration
# ---------------------
class NestedHomeSpawner(SystemUserSpawner):
    @property
    def volume_binds(self):
        # Bypass SystemUserSpawner's forced host_home -> homedir bind;
        # we manage the layering ourselves via c.DockerSpawner.volumes.
        return DockerSpawner.volume_binds.fget(self)

c.JupyterHub.spawner_class = NestedHomeSpawner

c.DockerSpawner.image = os.environ["HUB_NOTEBOOK_IMAGE"]
# Registry images (e.g. ghcr.io/...:internal) are re-checked on every spawn so
# moving tags pick up new builds; only changed layers are downloaded. Locally
# built images aren't in a registry, so pulling them would fail the spawn.
c.DockerSpawner.pull_policy = os.environ.get("HUB_NOTEBOOK_PULL_POLICY") or (
    "always" if "/" in c.DockerSpawner.image else "ifnotpresent"
)
c.DockerSpawner.network_name = os.environ["HUB_NETWORK_NAME"]
c.DockerSpawner.prefix = "nucleushub"

c.DockerSpawner.start_timeout = 300
c.SystemUserSpawner.run_as_root = True
c.DockerSpawner.remove = True
c.DockerSpawner.debug = True
c.DockerSpawner.use_internal_ip = True

c.DockerSpawner.notebook_dir = "~/"
c.DockerSpawner.env_keep.extend([
    "UV_INDEX",
    "EXTRA_PACKAGES"
])

c.DockerSpawner.volumes = {
    'nucleushub-user-{username}':   '/home/{username}',          # dotfiles, caches
    '/mnt/ssd/users/{username}/hub':    '/home/{username}/hub',     # real host data
    '/mnt/ssd/stacks/nucleushub/config': '/opt/localconfig',
    '/mnt/storage/data':            '/home/{username}/data',
    '/mnt/storage/engineering':  '/home/{username}/projects',
    'glycine-smb':                  '/home/{username}/glycine',
    '/var/lib/sss/pipes/nss':       '/var/lib/sss/pipes/nss'
}

c.DockerSpawner.read_only_volumes = {
    '/var/lib/sss/mc':      '/var/lib/sss/mc',
    '/etc/nsswitch.conf':   '/etc/nsswitch.conf'
}

c.SystemUserSpawner.environment = {
    'NB_USER':         '{username}',
    'NB_UID':          '{userid}',     # populated by SystemUserSpawner
    'NB_GID':          '{groupid}',    # ditto if your version exposes it; otherwise hardcode or compute
    'NB_UMASK':        '002',
    'CHOWN_HOME':      'yes',
    'CHOWN_HOME_OPTS': '',
    'CHOWN_EXTRA': '/opt/repo,/opt/noderoots',
    "JUPYTER_RUNTIME_DIR": "/tmp/jupyter-runtime" # Move runtime outside of mounted volume, so restarts clean up runtime info
}

c.DockerSpawner.extra_host_config = {
    "group_add": ["users"]
}

c.DockerSpawner.oauth_client_allowed_scopes = [
    "access:servers!server", 
    "shares!server",
    "read:users:name", 
    "shares!user", 
    "list:users", 
    "servers!user"]

c.JupyterHub.load_roles = [
    {
        "name": "user",
        "scopes": ["self", "shares!user", "read:users:name", "read:groups:name"],
    },
    {
        "name": "jupyterhub-idle-culler-role",
        "scopes": [
            "list:users",
            "read:users:activity",
            "read:servers",
            "delete:servers",
        ],
        "services": ["jupyterhub-idle-culler-service"],
    },
]

# Idle culler: stop single-user servers with no activity for a week.
# Containers are removed on stop (DockerSpawner.remove), but the named home
# volume and host mounts persist, so nothing on disk is lost.
c.JupyterHub.services = [
    {
        "name": "jupyterhub-idle-culler-service",
        "command": [
            sys.executable,
            "-m",
            "jupyterhub_idle_culler",
            "--timeout=604800",  # 7 days, in seconds
            "--cull-every=3600",  # check hourly
        ],
    },
]