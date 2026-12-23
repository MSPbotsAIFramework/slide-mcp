"""Slide-specific settings for the generated tools (see generated.py hooks)."""

UNTESTED = True
EMPTY_WRITE_UNKNOWN = True  # a 204 is reported as {"ok": true}; an empty 200/201/202 confirms nothing

# Secret values are removed from every answer except those of SECRET_TOOLS below.
DROP_FIELDS = ("url",)  # restore link address (the link itself is the credential)
DROP_PATTERN = r"^(.*_)?(password|passphrase|psk|private_key|pair_code|secret)$"

OVERWRITES = ("slide_agent_service_reset",)  # resets settings: custom values are lost

EXCLUDED = {
    "slide_billing_invoice_pdf": "binary PDF; the MCP text channel cannot carry it (figures: slide_billing_invoices)",
    "slide_billing_credit_memo_pdf": "binary PDF; the MCP text channel cannot carry it (figures: slide_billing_credit_memos)",
    "slide_billing_quote_pdf": "binary PDF; the MCP text channel cannot carry it (figures: slide_billing_quotes)",
}

SECRET_TOOLS = {
    "slide_agent_by_id": "[sensitive data: returns the agent's user-managed passphrases in plain text; every other tool withholds them]",
    "slide_agent_pre_pair": "[sensitive data: returns the one-time pair code of the new agent in plain text; every other tool withholds it]",
    "slide_network_by_id": "[sensitive data: returns IPsec pre-shared keys and WireGuard peer private keys in plain text; every other tool withholds them]",
    "slide_network_ipsec_conn_create": "[sensitive data: returns the IPsec pre-shared key in plain text; every other tool withholds it]",
    "slide_network_wgpeer_create": "[sensitive data: returns the WireGuard peer private key in plain text; every other tool withholds it]",
    "slide_image_by_id": "[sensitive data: returns the image export (Samba) password in plain text; every other tool withholds it]",
    "slide_image_create": "[sensitive data: returns the image export (Samba) password in plain text; every other tool withholds it]",
    "slide_virt_by_id": "[sensitive data: returns the VNC password of the virtual machine in plain text; every other tool withholds it]",
    "slide_virt_create": "[sensitive data: returns the VNC password of the virtual machine in plain text; every other tool withholds it]",
    "slide_saas_restore_link_create": "[sensitive data: returns the download link address (anyone holding it can download the data) in plain text; every other tool withholds it]",
}

_R = "Not undoable."
EFFECTS = {
    "slide_account_update": "Changes the account's alert e-mail addresses. Undo by setting the old list again.",
    "slide_agent_pre_pair": "Creates an agent record awaiting installation and issues a pair code. Not undone by any tool here; unused pre-paired agents are removed in Slide Console.",
    "slide_agent_pair": "Pairs a device with an agent using its pair code (creates the agent). Not undone by any tool here.",
    "slide_agent_update": "Changes agent settings (schedule, retention, alerts, volumes, sealing, SMB credentials). Previous values must be set again by hand; sealing/unsealing takes effect at once.",
    "slide_agent_passphrase_add": "Adds a user-managed passphrase to the agent. Reversible with slide_agent_passphrase_delete (the passphrase value is needed).",
    "slide_agent_passphrase_delete": "Deletes a user-managed passphrase of the agent. Snapshots protected only by it can no longer be opened; re-adding the same passphrase restores access. " + _R,
    "slide_agent_service_update": "Overwrites the agent's service verification settings. Reset to defaults with slide_agent_service_reset.",
    "slide_agent_service_reset": "Overwrites all of the agent's service verification settings with the system defaults. Custom settings are lost.",
    "slide_alert_update": "Resolves or reopens one alert. Reversible by sending the opposite state.",
    "slide_backup_start": "Starts a backup of the agent now. A running backup can't be cancelled with this server.",
    "slide_client_create": "Creates a client.",
    "slide_client_update": "Changes the client's name or comments. Reversible by setting the old values.",
    "slide_client_delete": "Deletes the client. Cannot be undone with this server.",
    "slide_device_update": "Changes the device's name, hostname, client assignment or backup mode. Reversible by setting the old values.",
    "slide_device_network_update": "Changes the device's network settings; tested after applying and rolled back by the device if invalid. A wrong but valid address can make the device unreachable.",
    "slide_device_power_off": "Powers the device off. It stays off until someone starts it on site; running backups stop.",
    "slide_device_reboot": "Reboots the device. Running backups and restores on it are interrupted.",
    "slide_device_vlancreate": "Creates a VLAN interface on the device. Reversible with slide_device_vlandelete.",
    "slide_device_vlanupdate": "Changes a VLAN interface of the device. Reversible by setting the old values.",
    "slide_device_vlandelete": "Deletes a VLAN interface of the device. Recreate it with slide_device_vlancreate; settings must be entered again.",
    "slide_hypervisor_create": "Connects a hypervisor host so its virtual machines can be discovered. Reversible in Slide Console.",
    "slide_hypervisor_update": "Changes the hypervisor's name or auto-protect and snapshot settings. Reversible.",
    "slide_hypervisor_vmprotect": "Creates a backupable agent for a virtual machine (billable). Not undone by any tool here.",
    "slide_nasagent_create": "Creates a NAS agent for an SMB share and stores the SMB credentials. Not undone by any tool here.",
    "slide_network_create": "Creates a network. Reversible with slide_network_delete.",
    "slide_network_update": "Changes network settings (DHCP, addressing, internet access, WireGuard). Reversible by setting the old values; clients on it may lose connectivity meanwhile.",
    "slide_network_delete": "Deletes the network with its IPsec, port-forward and WireGuard settings. Cannot be undone.",
    "slide_network_ipsec_conn_create": "Adds an IPsec connection to the network (generates a pre-shared key). Reversible with slide_network_ipsec_conn_delete.",
    "slide_network_ipsec_conn_update": "Changes an IPsec connection; traffic over it may drop. Reversible by setting the old values.",
    "slide_network_ipsec_conn_delete": "Deletes an IPsec connection; its pre-shared key is lost. Cannot be undone.",
    "slide_network_port_forward_create": "Opens a port forward on the network. Reversible with slide_network_port_forward_delete.",
    "slide_network_port_forward_update": "Changes a port forward. Reversible by setting the old values.",
    "slide_network_port_forward_delete": "Closes and deletes a port forward. Recreate it with slide_network_port_forward_create.",
    "slide_network_wgpeer_create": "Adds a WireGuard peer (generates its keys). Reversible with slide_network_wgpeer_delete.",
    "slide_network_wgpeer_update": "Changes a WireGuard peer's name or routed networks. Reversible by setting the old values.",
    "slide_network_wgpeer_delete": "Deletes a WireGuard peer; its keys are lost and its device must be configured again. Cannot be undone.",
    "slide_report_create": "Creates a report (without a schedule). Reversible with slide_report_delete.",
    "slide_report_update": "Changes the report's name, datasets, template or window. Reversible by setting the old values.",
    "slide_report_delete": "Deletes the report and its schedule. Cannot be undone.",
    "slide_report_schedule_set": "Creates or replaces the report's whole schedule (including recipients). The old schedule is lost.",
    "slide_report_schedule_update": "Changes parts of the report's schedule. Reversible by setting the old values.",
    "slide_report_schedule_delete": "Deletes the report's schedule; the report stays. Recreate it with slide_report_schedule_set.",
    "slide_report_send": "E-mails the report to the schedule's recipients now. Sent e-mails cannot be recalled.",
    "slide_file_restore_create": "Mounts a snapshot for file restore. Reversible with slide_file_restore_delete.",
    "slide_file_restore_delete": "Removes a file restore session. Files already pushed stay where they are; create a new session to browse again.",
    "slide_file_restore_push_create": "Copies a file from the restore to the protected system; with in_place options it replaces the file on that system. Not undoable with this server.",
    "slide_file_restore_push_update": "Changes the state of a push (for example cancels it). A push already finished is not undone.",
    "slide_image_create": "Exports a snapshot as an image on the device (iSCSI/NFS/Samba share). Reversible with slide_image_delete.",
    "slide_image_update": "Changes the iSCSI/NFS access settings of an image export. Reversible by setting the old values.",
    "slide_image_delete": "Removes the image export from the device. Recreate it from the snapshot with slide_image_create.",
    "slide_virt_create": "Starts a virtual machine from a snapshot on the device. Reversible with slide_virt_delete.",
    "slide_virt_update": "Changes or powers the virtual machine (resources, state, VNC, expiry). Changing the state stops or starts the machine at once.",
    "slide_virt_delete": "Deletes the virtual machine; changes made inside it are lost. The snapshot is untouched; a new machine can be started from it.",
    "slide_saas_backup_create": "Starts an on-demand SaaS backup of the resource. A running backup can be stopped with slide_saas_backup_cancel.",
    "slide_saas_backup_cancel": "Stops the running SaaS backup of this run only; data already backed up stays.",
    "slide_saas_discovery_create": "Starts an on-demand discovery of the SaaS tenant. Can be stopped with slide_saas_discovery_cancel.",
    "slide_saas_discovery_cancel": "Stops the running discovery of this run only.",
    "slide_resource_update": "Protects, pauses or resumes backups of a SaaS resource. Reversible by sending the old status.",
    "slide_tenant_update": "Changes a SaaS tenant's name, client, schedule, timezone, auto-protection or pause state. Reversible by setting the old values.",
    "slide_saas_restore_cloud_create": "Writes backed-up data into the live SaaS resource; in_place_overwrite permanently replaces current content. Not undoable with this server.",
    "slide_saas_restore_link_create": "Creates a download link for backed-up SaaS data. Revoke it with slide_saas_restore_revoke.",
    "slide_saas_restore_cancel": "Cancels a running cloud restore; data already written stays.",
    "slide_saas_restore_set_expiry": "Moves a download link's expiry. Reversible by setting the old value.",
    "slide_saas_restore_set_limit": "Sets or removes a download link's redemption limit. Reversible.",
    "slide_saas_restore_revive": "Makes a revoked download link usable again.",
    "slide_saas_restore_revoke": "Revokes a download link at once. Reversible with slide_saas_restore_revive until it expires.",
}
