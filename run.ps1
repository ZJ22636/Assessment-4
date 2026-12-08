#So can run as one command on windows. remove container after job is done
#Builds, runs waits and shows results + clean up
#Use:
#   powershell -ExecutionPolicy Bypass -File run.ps1 -Workers 4

param([int]$Workers = 4)
docker compose down #clear from previous runs
docker compose up --build -d --scale worker=$Workers #start 
Write-Host "Running with $Workers workers. Watch in another terminal: docker compose logs -f"
docker compose wait aggregator #block till aggregator done
docker compose logs aggregator # show summary
docker compose down #stop and remove all containers
Write-Host "Done, see results\hzz_mass.png and results\timings.csv"
