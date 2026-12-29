[[ $- == *i* ]] || return
shopt -s checkwinsize
PS1='\u@'"$(cat /etc/kubedryrun/name)"':\w\$ '
. /usr/share/bash-completion/bash_completion
. /usr/share/bash-completion/completions/kubectl
alias k=kubectl
complete -o default -F __start_kubectl k
