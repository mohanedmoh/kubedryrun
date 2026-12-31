In the namespace `turnstile`, the program `inspector` decides which images may run in this cluster. It refuses images without a version, so those that have no tag or the tag `latest`. But the API server does not ask it yet.

The inspector answers at `https://10.96.77.77/review`. The certificate of its CA is `/etc/kubernetes/turnstile/ca.crt`, and it wants no login.

1. Write the file `/etc/kubernetes/turnstile/inspector.kubeconfig`, which shows the API server the way to the inspector.
2. Write the file `/etc/kubernetes/turnstile/admission.yaml`, an AdmissionConfiguration for the plugin `ImagePolicyWebhook`. If the inspector gives no answer, no Pod may be created.
3. Turn this plugin on in the API server. The plugins that are on already stay on.

The API server must work again in the end.
