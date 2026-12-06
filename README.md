# System-architecture
## System architecture & Instruction for deploying ##

The project includes a container with two images:
| Image     | Usage |
| --------- | ------------------------ |
| `traefik` | Used as the proxy server |
| `nginx`   | Used as the web server   |

Compose the container inside the directory where docker-compose.yml file is located:
```
docker compose up -d
```

## Docker network ##
Name of the network for containers' called **front_net** with bridge mode.
Only exposed ports are for reverse proxy server, including 80 for web and 8080 for traefik's dashboard (localhost:8080).
Web server is isolated.

Subnet: **192.168.20.0/24**

## Using the python script ##
The script is written for the sake of convenience, to manage containers with ease.  
run command line as shown below to see available containers:
> For running the script you need to create virtual environment for python to install Psutil library.
> After creating it run: pip install psutil. 
```shell
$ python3 manage.py list

traefik_proxy_server
    |__Running: True
    |__/home/user/Documents/Projects/Docker/web_app/docker-compose.yml

web_server
    |__Running: True
    |__/home/user/Documents/Projects/Docker/web_app/docker-compose.yml
```

> If you get error from the script: [ERROR] Container executable was not found. ([Errno 2] No such file or directory: '<path to docker-desktop>')
> make sure that the path to docker-desktop is correct. If not, change the path to docker-desktop in system_exec_paths.json based on your operating system. 

You can proceed with corresponding operations as shown below.

> Running one container causes to run all two of them as they are dependent upon each other.
> See the docker-compose.yml file for more information.

| Subcommand      | Meaning | 
| ------------    | ------------------------------------------------------------ | 
| `version`       |   Get current version of the program.   					           |
| `start_all`     |   Run all containers sequentially.      					           |
| `list`          |   List only running containers by default, if no **all** subcommand was specified.        			               |
| `stop`          |   Stop a container. 				      					                 |
| `rm`            |   Remove a container.				      					                 |
| `rm_all`        |   Remove all containers.			      					      	       |
| `stop_all`      |   Stop all containers.				  					                   | 
| `start`         |   Start a container. 				      					                 |	  
| `status`        |   Check the status of a container.      					           |
| `info`          |   Display essential information about a container, including [State, Network, Platform, Mounts] |                         |

> Current version of the script is v1.5
