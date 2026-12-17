# VPN Troubleshooting Guide

## Common VPN Connection Issues

### 1. VPN Client Service Not Running
**Symptoms:** VPN client shows "Disconnected" or fails to start
**Resolution:**
- Open Services (services.msc) and verify "VPN Client Service" is running
- Restart the service if stopped
- Set startup type to "Automatic"

### 2. Expired or Revoked Credentials
**Symptoms:** Authentication fails, "Invalid credentials" error
**Resolution:**
- Verify VPN certificate has not expired (check Certificate Manager)
- Confirm user account is active in AD/Azure AD
- Re-enroll for VPN profile via IT self-service portal

### 3. Firewall/Antivirus Blocking VPN Ports
**Symptoms:** Connection times out, no authentication prompt
**Resolution:**
- Temporarily disable third-party firewall/antivirus
- Verify Windows Firewall allows VPN client (inbound/outbound)
- Check for corporate endpoint protection policies blocking ports 443, 1194, 500, 4500

### 4. DNS Resolution Failure
**Symptoms:** Can connect but cannot resolve internal resources
**Resolution:**
- Flush DNS: `ipconfig /flushdns`
- Verify DNS server assignment after VPN connect: `ipconfig /all`
- Try connecting via IP address instead of hostname

### 5. Device Posture/Compliance Check Failed
**Symptoms:** "Device not compliant" or "Posture assessment failed"
**Resolution:**
- Ensure OS is updated to minimum supported version
- Verify disk encryption (BitLocker/FileVault) is enabled
- Confirm endpoint protection agent is running and updated
- Reboot device and retry

### 6. Split Tunneling Misconfiguration
**Symptoms:** Internet works but internal resources inaccessible (or vice versa)
**Resolution:**
- Verify split tunneling policy matches organizational requirements
- Check routing table: `route print` (Windows) or `netstat -rn` (macOS)
- Contact IT to confirm correct routing configuration

### 7. Certificate/Profile Corruption
**Symptoms:** VPN client crashes on connect or shows cryptic errors
**Resolution:**
- Delete and re-download VPN profile from IT portal
- Clear VPN client cache/app data
- Reinstall VPN client software

## Escalation Path

1. **Tier 1 (Service Desk):** Basic troubleshooting (steps 1-4)
2. **Tier 2 (Network Team):** Certificate issues, posture checks, routing (steps 5-6)
3. **Tier 3 (Security/Infra):** Profile corruption, policy changes, infrastructure outages (step 7)

## Approval-Required Actions

The following actions require IT approval before execution:
- Resetting user VPN credentials/certificates
- Modifying firewall rules or network policies
- Reinstalling VPN client software (requires admin rights)
- Changing device compliance policies
- Escalating to VPN infrastructure team for gateway issues

## Knowledge Base Metadata

- **Category:** VPN / Network
- **Last Updated:** 2024-01-15
- **Owner:** IT Network Operations
- **Related Tickets:** TKT-VPN-001 through TKT-VPN-047
