from typing import Optional


def reschedule_pod(namespace: str, label_selector: str) -> Optional[str]:
    """Delete one pod so that its controller recreates it.

    The Kubernetes client is imported lazily: the rest of the framework (and its
    test suite) must work on a host without cluster credentials, and a healing
    action is the only step that needs them.

    In production this belongs in a proper operator/controller rather than in a
    fire-and-forget helper.
    """
    try:
        from kubernetes import client, config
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
