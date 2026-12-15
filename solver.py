# /// script
# requires-python = ">=3.14"
# dependencies = [
#     "networkx>=3.7",
# ]
# ///
import csv
import networkx as nx
from itertools import combinations
from datetime import datetime, timedelta

def read_data_to_list(filePath):
    with open(filePath, "r") as f:
        return list(csv.DictReader(f))

#lod = list of dictionaries
def lod_to_graph(lod):
    G = nx.Graph()
    for edge in lod:
        G.add_edge(int(edge["Starting Node"]), int(edge["Ending node"]), distance = float(edge["Distance (feet)"]), priority = int(edge["Busyness"]))
    return G

def normalize_edge(u, v):
    return (min(u, v), max(u, v))

def init_graph(pathtofile):
    return lod_to_graph(read_data_to_list(pathtofile))

def rpp_solve_phase(graph, reqEdges, startNode, endNode = None):
    if not reqEdges:
        if endNode and startNode != endNode:
            shortestPath = nx.shortest_path(graph, source = startNode, target = endNode, weight = 'distance')
            shortestPathLeng = nx.shortest_path_length(graph, source = startNode, target = endNode, weight = 'distance')
            return list(zip(shortestPath[:-1], shortestPath[1:])), endNode, shortestPathLeng
        return [], startNode, 0
    

    requierdGraph = nx.MultiGraph()
    requierdGraph.add_node(startNode)
    if endNode is not None:
        requierdGraph.add_node(endNode)
    
    for u, v in reqEdges:
        requierdGraph.add_edge(u, v, weight = graph[u][v]['distance'])
    #a component is a group of paths/streets that are connected
    components = list(nx.connected_components(requierdGraph))

    if len(components) > 1:
        tempGraph = nx.Graph()
        bridges = {}

        for i,j in combinations(range(len(components)), 2):
            bestDistance = float('inf')
            bestPair = None

            #create minimum connecting graph of islands
            for u in components[i]:
                for v in components[j]:
                    dist = nx.shortest_path_length(graph, u, v, weight= 'distance')
                    if dist < bestDistance:
                        bestDistance = dist
                        bestPair = (u, v)
            tempGraph.add_edge(i, j, weight = bestDistance)
            bridges[(i , j)] = bestPair
            
        
        #connect islands 
        for i, j in nx.minimum_spanning_tree(tempGraph).edges():
            u, v = bridges.get((i, j)) or bridges.get((j, i))
            path = nx.shortest_path(graph, u, v, weight = 'distance')
            for a, b in zip(path[:-1], path [1:]):
                requierdGraph.add_edge(a, b, weight = graph[a][b]['distance'])
        
    canidates = [endNode] if endNode is not None else list(requierdGraph.nodes())
    #bestDist is best dist bteween nodes while bestDistance is best distance between islands from above
    bestTour, bestEnd, bestDist = None, None, float('inf')

    for canidateEnd in canidates:
    #augmentedGraph is the graph that the odd nodes are 'evenized' (idk if thats the word for it)
        augmentedGraph = requierdGraph.copy()
        oddNodes = [n for n, d in augmentedGraph.degree() if d % 2 == 1]

        for startOrEnd in (startNode, canidateEnd):
            if startOrEnd in oddNodes:
                oddNodes.remove(startOrEnd)
            else:
                oddNodes.append(startOrEnd)
        
        #for all combos of 2 odd nodes find the shortest path add the negative distance so I can use max edge func to find  slmallest edge
        if oddNodes:
            evenizedOdds = nx.Graph()
            for u, v in combinations(oddNodes, 2):
                dist = nx.shortest_path_length(graph, u, v, weight = 'distance')
                evenizedOdds.add_edge(u, v, weight = -dist)

            for u, v in nx.max_weight_matching(evenizedOdds, maxcardinality = True):
                path = nx.shortest_path(graph, u, v, weight = 'distance')
                for a, b in zip(path[:-1], path[1:]):
                    augmentedGraph.add_edge(a, b, weight = graph[a][b]['distance'])
            
        if startNode == canidateEnd:
            trail = list(nx.eulerian_circuit(augmentedGraph, source= startNode))
        else:
            trail = list(nx.eulerian_path(augmentedGraph, source = startNode))

        trailDist = sum(graph[u][v]['distance'] for u,v in trail)
        
        if trailDist < bestDist:
            bestDist = trailDist
            bestTour = trail
            bestEnd = canidateEnd
        
    return bestTour, bestEnd, bestDist

def solveThreeTier(graph, depot):
    visited = set()
    t1edges = [(u, v) for u, v, d in graph.edges(data = True) if d['priority'] == 3]
    tour1, end1, dist1 = rpp_solve_phase(graph, t1edges, depot)
    visited.update(normalize_edge(u, v) for u, v in tour1)

    t2edges = [(u, v) for u, v, d in graph.edges(data = True) if d['priority'] == 2 and normalize_edge(u, v) not in visited]
    tour2, end2, dist2 = rpp_solve_phase(graph, t2edges, end1)
    visited.update(normalize_edge(u, v) for u, v in tour2)

    t3edges = [(u, v) for u, v, d in graph.edges(data = True) if d['priority'] in (1, 0) and normalize_edge(u, v) not in visited]
    tour3, end3, dist3 = rpp_solve_phase(graph, t3edges, end2, depot)

    fullTour = tour1 + tour2 + tour3
    fullDist = dist1 + dist2 + dist3
    return fullTour, fullDist

def solveTwoTier(graph, depot):
    visited = set()
    t1edges = [(u, v) for u, v, d in graph.edges(data = True) if d['priority'] == 3]
    tour1, end1, dist1 = rpp_solve_phase(graph, t1edges, depot)
    visited.update(normalize_edge(u, v) for u, v in tour1)
    t2edges = [(u, v) for u, v, d in graph.edges(data = True) if d['priority'] in (2, 1, 0) and normalize_edge(u, v) not in visited]
    
    tour2, end2, dist2 = rpp_solve_phase(graph, t2edges, end1, depot)

    fullTour = tour1 + tour2
    fullDist = dist1 + dist2
    return fullTour, fullDist


def write_path_to_file(G, solvedPath, fileName):
    with open(fileName, 'w') as file:
            file.write("startNode, endNode, distance(ft)\n")
            for edge in solvedPath:
                edgeData = G.get_edge_data(edge[0], edge[1])
                file.write(str(edge[0]))
                file.write(', ')
                file.write(str(edge[1]))
                file.write(', ')
                file.write(str(edgeData['distance']))
                file.write('\n')

def make_animation_CSV(G, solvedPath, fileName):
    baseTime = datetime(2026, 1, 1, 0, 0, 0)
    currTime = baseTime
    spdFTperSec = 4.0

    with open(fileName, "w", newline= "") as file:
        writer = csv.writer(file)
        writer.writerow(["step", "u", "v", "distance", "start_time", "end_time", "wkt"])
        for step, (u, v) in enumerate(solvedPath, start = 1):
            dist = G[u][v]["distance"]
            dur = timedelta(seconds= dist / spdFTperSec)
            endTime = currTime + dur
            x1, y1 = node_coords[u]
            x2, y2 = node_coords[v]
            wkt = f"LINESTRING ({x1} {y1}, {x2} {y2})"
            writer.writerow([step, u, v, dist, currTime.isoformat(), endTime.isoformat(), wkt])
            currTime = endTime            


def main() -> None:
    G = init_graph("path_data.csv")
    solvedPath, solvedPathDist = solveThreeTier(G, 17)
    solvedPath2teir, solvedPath2teirDist = solveTwoTier(G, 17) 
    print('the optimal 3 teir solution distance is ', solvedPathDist, ' feet')
    print('the optimal 2 teir solution distance is ', solvedPath2teirDist, ' feet')
    print('the sum of all paths without a rout is ', G.size(weight= 'distance'), ' feet')
    make_animation_CSV(G, solvedPath, "animation.csv")
    write_path_to_file(G, solvedPath, "three_tierd_path.csv")
    write_path_to_file(G, solvedPath2teir, "two_tier_path.csv")




    



if __name__ == "__main__":
    main()
