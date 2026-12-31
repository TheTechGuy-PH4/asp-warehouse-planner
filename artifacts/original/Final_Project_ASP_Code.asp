%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Final Project: ASP Code for Warehouse Robot Problem
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

% Initialize grid cells (nodes)
init(object(node,1), value(at, pair(1, 1))).
init(object(node,2), value(at, pair(2, 1))).
init(object(node,3), value(at, pair(3, 1))).
init(object(node,4), value(at, pair(4, 1))).
init(object(node,5), value(at, pair(1, 2))).
init(object(node,6), value(at, pair(2, 2))).
init(object(node,7), value(at, pair(3, 2))).
init(object(node,8), value(at, pair(4, 2))).
init(object(node,9), value(at, pair(1, 3))).
init(object(node,10), value(at, pair(2, 3))).
init(object(node,11), value(at, pair(3, 3))).
init(object(node,12), value(at, pair(4, 3))).
init(object(node,13), value(at, pair(1, 4))).
init(object(node,14), value(at, pair(2, 4))).
init(object(node,15), value(at, pair(3, 4))).
init(object(node,16), value(at, pair(4, 4))).

% Initialize highways (cells that are off-limits for putting down shelves)
init(object(highway,4), value(at, pair(4, 1))).
init(object(highway,8), value(at, pair(4, 2))).
init(object(highway,12), value(at, pair(4, 3))).
init(object(highway,13), value(at, pair(1, 4))).
init(object(highway,14), value(at, pair(2, 4))).
init(object(highway,15), value(at, pair(3, 4))).
init(object(highway,16), value(at, pair(4, 4))).

% Initialize picking stations (where products need to be delivered)
init(object(pickingStation,1), value(at, pair(1, 3))).
init(object(pickingStation,2), value(at, pair(3, 1))).

% Initialize robots
init(object(robot,1), value(at, pair(4, 3))).
init(object(robot,2), value(at, pair(2, 2))).

% Initialize shelves (locations where products are stored)
init(object(shelf,1), value(at, pair(3, 3))).
init(object(shelf,2), value(at, pair(2, 1))).
init(object(shelf,3), value(at, pair(2, 3))).
init(object(shelf,4), value(at, pair(2, 2))).
init(object(shelf,5), value(at, pair(3, 2))).
init(object(shelf,6), value(at, pair(1, 2))).

% Initialize products (stored on specific shelves)
init(object(product,1), value(on, pair(3, 1))).
init(object(product,2), value(on, pair(4, 1))).
init(object(product,3), value(on, pair(6, 4))).
init(object(product,4), value(on, pair(5, 1))).

% Initialize orders (what needs to be delivered and where)
init(object(order,1), value(pickingStation,1)).
init(object(order,1), value(line, pair(1, 1))).
init(object(order,1), value(line, pair(3, 4))).

init(object(order,2), value(pickingStation,2)).
init(object(order,2), value(line, pair(2, 1))).

init(object(order,3), value(pickingStation,2)).
init(object(order,3), value(line, pair(4, 1))).

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Hard constraints (collision‐avoidance, action preconditions, highways)
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

% 1. No two robots occupy the same cell at the same time:
:- holds(object(robot,R1), at(pair(X,Y)), T),
   holds(object(robot,R2), at(pair(X,Y)), T),
   R1 != R2.
kd
% 2. No robot carrying a shelf collides with other shelves:
:- holds(object(robot,R), at(pair(X,Y)), T),
   holds(object(shelf,S),  at(pair(X,Y)), T),
   holds(object(robot,R), carries(S2), T),
   S != S2.

% 3. No swapping: two robots cannot swap positions in one step:
:- occurs(object(robot,R1), move(DX,DY), T),
   occurs(object(robot,R2), move(-DX,-DY), T),
   holds(object(robot,R1), at(pair(X,Y)), T-1),
   holds(object(robot,R2), at(pair(X2,Y2)), T-1),
   X2 = X + DX, Y2 = Y + DY,
   R1 != R2.

% 4. Cannot put down a shelf on a highway cell:
:- occurs(object(robot,R), putdown, T),
   holds(object(robot,R), at(pair(X,Y)), T-1),
   init(object(highway,_), value(at,pair(X,Y))).

% 5. Pickup precondition: shelf must be present and robot not already carrying one:
:- occurs(object(robot,R), pickup, T),
   holds(object(robot,R), carries(_), T-1).
:- occurs(object(robot,R), pickup, T),
   holds(object(robot,R), at(pair(X,Y)), T-1),
   init(object(shelf,S), value(at,pair(X,Y))),
   not holds(object(shelf,S), at(pair(X,Y)), T-1).

% 6. Deliver precondition: must be at correct station and have enough units:
:- occurs(object(robot,R), deliver(O,I,U), T),
   holds(object(robot,R), at(pair(Xp,Yp)), T-1),
   not init(object(pickingStation,O), value(at,pair(Xp,Yp))).
:- occurs(object(robot,R), deliver(O,I,U), T),
   holds(object(robot,R), carries(S), T-1),
   holds(object(product,I), value(on,pair(S,Q)), T-1),
   Q < U.

% 7. Time 0 initialization for holds/3:
holds(object(robot,R),    at(pair(X,Y)),   0) :- init(object(robot,R),    value(at,pair(X,Y))).
holds(object(shelf,S),     at(pair(X,Y)),   0) :- init(object(shelf,S),     value(at,pair(X,Y))).
holds(object(product,I),   value(on,pair(S,Q)), 0) :- init(object(product,I),   value(on,pair(S,Q))).

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% EFFECT AXIOMS for carries
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

% 1. Pickup effect: picking up S at T makes you carry S at T
holds(object(robot,R), carries(S), T) :-
    occurs(object(robot,R), pickup, T),
    holds(object(robot,R), at(pair(X,Y)), T-1),
    holds(object(shelf,S),  at(pair(X,Y)), T-1).

% 2. Persistence (inertia): if you carried S at T-1 and didn’t put it down at T, you still carry it
holds(object(robot,R), carries(S), T) :-
    holds(object(robot,R), carries(S), T-1),
    not occurs(object(robot,R), putdown, T).

% 3. Putdown effect: putting down S at T means you no longer carry S at T
:- occurs(object(robot,R), putdown, T),
   holds(object(robot,R), carries(S), T).

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Optimal 13-Step Action Plan for Instance above
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

occurs(object(robot,1), move(-1,0), 1).
occurs(object(robot,2), move(-1,0), 1).

occurs(object(robot,1), move(-1,0), 2).
occurs(object(robot,2), pickup,      2).

occurs(object(robot,2), move(0,1),   3).
occurs(object(robot,1), pickup,      4).
occurs(object(robot,2), deliver(1,3,4), 4).

occurs(object(robot,1), move(-1,0),  5).
occurs(object(robot,2), move(0,-1),  5).

occurs(object(robot,1), deliver(1,1,1), 6).
occurs(object(robot,2), putdown,     6).

occurs(object(robot,1), putdown,     7).
occurs(object(robot,2), move(1,0),   7).

occurs(object(robot,1), move(1,0),   8).
occurs(object(robot,2), move(1,0),   8).

occurs(object(robot,1), move(0,-1),  9).
occurs(object(robot,2), pickup,      9).

occurs(object(robot,1), pickup,     10).
occurs(object(robot,2), move(0,-1),10).

occurs(object(robot,1), move(1,0),  11).
occurs(object(robot,2), deliver(3,4,1),11).

occurs(object(robot,1), move(0,-1), 12).
occurs(object(robot,2), move(1,0),  12).

occurs(object(robot,1), deliver(2,2,1),13).