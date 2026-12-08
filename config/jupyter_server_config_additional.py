import os
# Additional configuration for the nucleus jupyter environment
# c.Application.log_level = "DEBUG"

# Launch in home directory
home_dir = os.environ.get("HOME", "/home/jovyan")
# c.ServerApp.root_dir = home_dir 

# Extra node roots so we can install the language server
c.LanguageServerManager.extra_node_roots = [
    "/opt/noderoots",
    "/opt/conda/lib"
]

c.LabApp.custom_css = True

c.JupyterLabTemplates.allowed_extensions = ["*.ipynb"]
c.JupyterLabTemplates.template_dirs = [
    "/opt/repo/templates",
    "/opt/conda/lib/python3.13/site-packages/notebooks",
    f"{home_dir}/shared/templates",
]
c.JupyterLabTemplates.include_default = False
c.JupyterLabTemplates.include_core_paths = True
c.JupyterLabTemplates.template_label = "Template"

# Kernel culling: shut down kernels that have been idle (no execution activity)
# for longer than cull_idle_timeout. Busy kernels (long-running cells) are kept.
c.MappingKernelManager.cull_idle_timeout = 48 * 60 * 60  # seconds idle before culling
c.MappingKernelManager.cull_interval = 5 * 60  # how often to check, in seconds
c.MappingKernelManager.cull_busy = False  # never kill a kernel mid-execution
c.MappingKernelManager.cull_connected = False  # cull even if a browser tab is still open

# File config
c.ContentsManager.allow_hidden = True
c.FileContentsManager.always_delete_dir = True

# Set default terminal shell
c.NotebookApp.terminado_settings = {"shell_command": ["/bin/zsh"]}

# Server proxies
c.ServerProxy.servers = {
    "copyparty": {
        "command": ["/opt/repo/bin/copyparty.sh", "{port}"],
        "timeout": 30,
        "absolute_url": True,
        "new_browser_tab": True,
        "launcher_entry": {
            "enabled": False
        }
    }
}