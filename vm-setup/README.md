# VM Setup for Testing

Scripts to create Windows and Debian/Ubuntu VMs for testing using libvirt/KVM.

## Prerequisites

1. **Start libvirtd:**
   ```bash
   sudo systemctl start libvirtd
   sudo systemctl enable libvirtd
   ```

2. **Download ISOs to ~/Downloads:**
   - Windows 11: https://www.microsoft.com/software-download/windows11
   - Debian 12: https://www.debian.org/download
   - Ubuntu 24.04: https://ubuntu.com/download/desktop

   VM disk images will be stored in `~/Downloads/` alongside the ISOs.

## Usage

### Create Windows VM
```bash
# If ISO is at ~/Downloads/Win11.iso
./create-windows-vm.sh

# Or specify path
./create-windows-vm.sh /path/to/windows.iso
```

### Create Debian VM
```bash
# If ISO is at ~/Downloads/debian-12.iso
./create-debian-vm.sh

# Or specify path
./create-debian-vm.sh /path/to/debian.iso
```

### Create Ubuntu VM
```bash
# If ISO is at ~/Downloads/ubuntu-24.04.iso
./create-ubuntu-vm.sh

# Or specify path
./create-ubuntu-vm.sh /path/to/ubuntu.iso
```

## VM Specifications

### Windows 11
- Name: `windows11-test`
- RAM: 4GB
- CPUs: 2
- Disk: 60GB (qcow2, thin provisioned)
- UEFI boot with TPM 2.0 (required for Windows 11)

### Debian/Ubuntu
- Name: `debian-test` / `ubuntu-test`
- RAM: 2GB
- CPUs: 2
- Disk: 30GB (qcow2, thin provisioned)
- UEFI boot

## Managing VMs

### Using virt-manager (GUI)
```bash
virt-manager
```

### Using virsh (CLI)

List all VMs:
```bash
virsh list --all
```

Start a VM:
```bash
virsh start windows11-test
virsh start debian-test
```

Stop a VM (graceful):
```bash
virsh shutdown windows11-test
```

Force stop:
```bash
virsh destroy windows11-test
```

Connect to console:
```bash
virt-viewer windows11-test
```

Delete a VM and its disk:
```bash
virsh undefine windows11-test --remove-all-storage
```

## Networking

VMs use the default NAT network. They can:
- Access the internet
- Access the host at `192.168.122.1`
- Cannot be accessed from outside the host (by default)

To find VM IP address:
```bash
virsh domifaddr windows11-test
```

## Notes

- Disk images use qcow2 format with thin provisioning (only uses space as needed)
- VNC graphics listen on localhost only (secure by default)
- Windows 11 requires TPM 2.0 - included in the setup
- All VMs use UEFI boot (not legacy BIOS)
