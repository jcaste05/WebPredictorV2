# Logging System: Fluent Bit on k3s (ARM32)

Fluent Bit log collection deployment for k3s on Raspberry Pi 3.

## Table of Contents
1. [Overview](#overview)
2. [Requirements](#requirements)
3. [Deployment](#deployment)
4. [Log Access](#log-access)
5. [Log Rotation](#log-rotation)

---

## Overview

Simple file-based logging:

```
Pods → /var/log/pods/ → Fluent Bit → /var/log/webpredictor/webpredictor.log
```

**Resources**: ~100 MB RAM  
**Output**: `/var/log/webpredictor/webpredictor.log`

---

## Requirements

- K3s cluster running
- Namespace `webpredictor` created
- `kubectl` configured
- ~100 MB RAM available
- SSH access to Raspberry Pi

---

## Deployment

### Apply manifest

```bash
kubectl apply -f k8s/fluent-bit.yml
```

Creates: ServiceAccount, ClusterRole, ClusterRoleBinding, ConfigMap, DaemonSet

### Verify deployment

```bash
kubectl get pods -n webpredictor -l app=fluent-bit
```

Expected output:
```
NAME               READY   STATUS    RESTARTS   AGE
fluent-bit-xxxxx   1/1     Running   0          30s
```

### Check Fluent Bit logs

```bash
kubectl logs -n webpredictor -l app=fluent-bit --tail=50
```

Look for:
```
[ info] [output:file:file.0] worker #0 started
[ info] [input:tail:tail.0] inotify_fs_add(): watching /var/log/pods/webpredictor_api-*/api/0.log
```

---

## Log Access

### Log location

```
/var/log/webpredictor/webpredictor.log
```

### Access via SSH

```bash
# Check log file
ls -lh /var/log/webpredictor/

# View logs in real-time
tail -f /var/log/webpredictor/webpredictor.log

# View last 50 lines
tail -n 50 /var/log/webpredictor/webpredictor.log

# Search for errors
grep -i "error" /var/log/webpredictor/webpredictor.log

# Paginated view
less /var/log/webpredictor/webpredictor.log
```

---

## Log Rotation

### Configure logrotate

Create `/etc/logrotate.d/webpredictor`:

```
/var/log/webpredictor/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    create 0644 root root
    sharedscripts
    postrotate
        /usr/bin/kubectl rollout restart daemonset/fluent-bit -n webpredictor > /dev/null 2>&1 || true
    endscript
}
```

### Test rotation

```bash
sudo logrotate -f /etc/logrotate.d/webpredictor
ls -lh /var/log/webpredictor/
```

---

## Useful Commands

### Fluent Bit management

```bash
kubectl get pods -n webpredictor -l app=fluent-bit
kubectl logs -n webpredictor -l app=fluent-bit --tail=100
kubectl rollout restart daemonset/fluent-bit -n webpredictor
kubectl get configmap -n webpredictor fluent-bit-config -o yaml
kubectl top pods -n webpredictor -l app=fluent-bit
kubectl delete -f k8s/fluent-bit.yml
```

---

## Configuration

### Fluent Bit config

From [k8s/fluent-bit.yml](k8s/fluent-bit.yml):

```yaml
    [SERVICE]
        Flush        1
        Log_Level    info

    [INPUT]
        Name              tail
        Path              /var/log/pods/webpredictor_*/*/*.log
        Tag               kube.*
        Refresh_Interval  5
        Mem_Buf_Limit     5MB
        Skip_Long_Lines   On
        Read_from_Head    False

    [OUTPUT]
        Name   file
        Match  *
        Path   /logs/
        File   webpredictor.log
        Format plain
```

### Directory structure

```
/var/log/
├── pods/webpredictor_api-xxx/api/0.log       (input)
├── pods/webpredictor_postgres-xxx/postgres/0.log
├── pods/webpredictor_redis-xxx/redis/0.log
└── webpredictor/webpredictor.log             (output)
```
