#!/usr/bin/env bash
set -euo pipefail

# Get the real user's home directory even if run with sudo
if [ -n "${SUDO_USER:-}" ]; then
    REAL_HOME=$(getent passwd "$SUDO_USER" | cut -d: -f6)
else
    REAL_HOME="$HOME"
fi

# Configuration
VM_NAME="ubuntu-test"
ISO_PATH="${1:-$REAL_HOME/Downloads/ubuntu-24.04.iso}"
ISO_COPY="$REAL_HOME/Downloads/${VM_NAME}-installer.iso"
DISK_SIZE="30G"
RAM="2048"  # 2GB
CPUS="2"
DISK_PATH="$REAL_HOME/Downloads/${VM_NAME}.qcow2"

echo "Creating Ubuntu VM: $VM_NAME"
echo "ISO: $ISO_PATH"
echo "Disk: $DISK_PATH ($DISK_SIZE)"
echo "RAM: ${RAM}MB, CPUs: $CPUS"
echo ""

# Check if ISO exists
if [ ! -f "$ISO_PATH" ]; then
    echo "ERROR: ISO not found at $ISO_PATH"
    echo "Usage: $0 [path-to-ubuntu-iso]"
    exit 1
fi

# Copy ISO to protect original from deletion
echo "Copying ISO to VM-specific location (protects original)..."
cp "$ISO_PATH" "$ISO_COPY"
echo "ISO copied to: $ISO_COPY"
echo ""

# Check if VM already exists
if virsh list --all | grep -q "$VM_NAME"; then
    echo "ERROR: VM '$VM_NAME' already exists"
    echo "To delete it: virsh destroy $VM_NAME; virsh undefine $VM_NAME --remove-all-storage"
    exit 1
fi

# Ensure default network exists
if ! virsh net-list --all | grep -q "default"; then
    echo "Creating default network..."
    cat > /tmp/default-network.xml <<EOF
<network>
  <name>default</name>
  <forward mode='nat'/>
  <bridge name='virbr0' stp='on' delay='0'/>
  <ip address='192.168.122.1' netmask='255.255.255.0'>
    <dhcp>
      <range start='192.168.122.2' end='192.168.122.254'/>
    </dhcp>
  </ip>
</network>
EOF
    virsh net-define /tmp/default-network.xml
    rm /tmp/default-network.xml
    echo "Default network created."
fi

# Start default network if not active
if ! virsh net-list | grep -q "default"; then
    echo "Starting default network (requires sudo)..."
    sudo virsh net-start default
    virsh net-autostart default
fi

# Create the VM
# Boot order: hd first, then cdrom - this way after install it boots from disk automatically
nix-shell -p virt-manager --run "virt-install \
    --name "$VM_NAME" \
    --ram "$RAM" \
    --vcpus "$CPUS" \
    --disk path="$DISK_PATH",size="${DISK_SIZE%G}",format=qcow2,bus=virtio \
    --os-variant ubuntu24.04 \
    --network network=default \
    --graphics vnc,listen=127.0.0.1 \
    --cdrom "$ISO_COPY" \
    --boot uefi,cdrom,hd \
    --noautoconsole"

echo ""
echo "Ubuntu VM created successfully!"
echo "Connect with: virt-manager"
echo "Or VNC viewer at: localhost:5900"
echo ""
echo "To manage the VM:"
echo "  Start:   virsh start $VM_NAME"
echo "  Stop:    virsh shutdown $VM_NAME"
echo "  Destroy: virsh destroy $VM_NAME"
echo "  Delete:  virsh undefine $VM_NAME --nvram --remove-all-storage"
echo ""
echo "Note: Original ISO at $ISO_PATH is safe and won't be deleted with the VM"
