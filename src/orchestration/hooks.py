from typing import Optional
from kubernetes import client, config

def reschedule_pod(namespace: str, label_selector: str) -> Optional[str]:
    # Minimal example: delete a pod to allow deployment to recreate it.
    # In production, use a proper operator/controller.
    try:
        config.load_kube_config()
        v1 = client.CoreV1Api()
        pods = v1.list_namespaced_pod(namespace=namespace, label_selector=label_selector)
        if not pods.items:
            return "No pods matched"
        name = pods.items[0].metadata.name
        v1.delete_namespaced_pod(name=name, namespace=namespace)
        return f"Requested reschedule for {name}"
    except Exception as e:
        return f"Error: {e}"
