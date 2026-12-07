#Kubernetes version to start run. remove container after job is done
#Usage
#powershell -ExecutionPolicy Bypass -File .\run_k8s.ps1 -Workers 4

param([int]$Workers = 4)

#clear previous run
kubectl delete -f k8s/ --ignore-not-found

#build image
docker build -t hzz-app:1.0 .

#start broker
kubectl apply -f k8s/rabbitmq.yaml
kubectl rollout status deployment/rabbitmq --timeout=180s

kubectl apply -f k8s/coordinator.yaml -f k8s/aggregator.yaml

#set num workers
(Get-Content k8s/worker.yaml) -replace "parallelism: \d+", "parallelism: $Workers" | kubectl apply -f -

Write-Host "Running with $Workers workers"

#block till aggregator is done
kubectl wait --for=condition=complete job/aggregator --timeout=2h

#show summary
kubectl logs job/aggregator

#remove everythin
kubectl delete -f k8s/

Write-Host "Done"
