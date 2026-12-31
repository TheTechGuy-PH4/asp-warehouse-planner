% Maintained bounded warehouse transition model. No instance or plan is embedded.
#const horizon=13.
time(0..horizon).
step(1..horizon).
cell(X,Y) :- init(object(node,_),value(at,pair(X,Y))).
highway(X,Y) :- init(object(highway,_),value(at,pair(X,Y))).
robot(R) :- init(object(robot,R),value(at,_)).
shelf(S) :- init(object(shelf,S),value(at,_)).
station(P,X,Y) :- init(object(pickingStation,P),value(at,pair(X,Y))).
order_station(O,P) :- init(object(order,O),value(pickingStation,P)).
demand(O,I,U) :- init(object(order,O),value(line,pair(I,U))).
initial_stock(I,S,U) :- init(object(product,I),value(on,pair(S,U))).
stock_range(I,S,0..Q) :- initial_stock(I,S,Q).
remaining_range(O,I,0..Q) :- demand(O,I,Q).
direction(1,0;-1,0;0,1;0,-1).
rat(R,X,Y,0) :- init(object(robot,R),value(at,pair(X,Y))).
sat(S,X,Y,0) :- init(object(shelf,S),value(at,pair(X,Y))).
stock(I,S,U,0) :- initial_stock(I,S,U).
remaining(O,I,U,0) :- demand(O,I,U).

loaded(R,T) :- carrying(R,_,T).
transported(S,T) :- carrying(_,S,T).

candidate(R,move(DX,DY),T) :-
    step(T), rat(R,X,Y,T-1), direction(DX,DY), cell(X+DX,Y+DY).
candidate(R,pickup,T) :-
    step(T), rat(R,X,Y,T-1), sat(S,X,Y,T-1), not loaded(R,T-1), not transported(S,T-1).
candidate(R,putdown,T) :-
    step(T), carrying(R,_,T-1), rat(R,X,Y,T-1), not highway(X,Y).
candidate(R,deliver(O,I,U),T) :-
    step(T), carrying(R,S,T-1), rat(R,X,Y,T-1),
    order_station(O,P), station(P,X,Y), demand(O,I,D), U=1..D,
    stock(I,S,Q,T-1), Q>=U, remaining(O,I,N,T-1), N>=U.

0 { occurs(object(robot,R),A,T) : candidate(R,A,T) } 1 :- robot(R), step(T).
:- occurs(object(robot,R),A,T), not candidate(R,A,T).
:- occurs(object(robot,R),_,T), not step(T).
:- occurs(object(robot,R),_,_), not robot(R).
:- robot(R),step(T),2 { occurs(object(robot,R),A,T) : candidate(R,A,T) }.

moved(R,T) :- occurs(object(robot,R),move(_,_),T).
dropped(R,T) :- occurs(object(robot,R),putdown,T).
rat(R,X+DX,Y+DY,T) :-
    occurs(object(robot,R),move(DX,DY),T), rat(R,X,Y,T-1), step(T).
rat(R,X,Y,T) :- step(T),rat(R,X,Y,T-1),not moved(R,T).
carrying(R,S,T) :-
    occurs(object(robot,R),pickup,T),rat(R,X,Y,T-1),sat(S,X,Y,T-1),step(T).
carrying(R,S,T) :- step(T),carrying(R,S,T-1),not dropped(R,T).
sat(S,X,Y,T) :- step(T),carrying(R,S,T-1),rat(R,X,Y,T).
sat(S,X,Y,T) :- step(T),sat(S,X,Y,T-1),not transported(S,T-1).

stock(I,S,V,T) :-
    step(T),stock(I,S,Q,T-1),
    N=#sum { U,R,O : occurs(object(robot,R),deliver(O,I,U),T),carrying(R,S,T-1) },
    V=Q-N, stock_range(I,S,V).
remaining(O,I,V,T) :-
    step(T),remaining(O,I,Q,T-1),
    N=#sum { U,R : occurs(object(robot,R),deliver(O,I,U),T) },
    V=Q-N, remaining_range(O,I,V).

:- time(T),rat(R1,X,Y,T),rat(R2,X,Y,T),R1<R2.
:- step(T),rat(R1,X1,Y1,T-1),rat(R2,X2,Y2,T-1),
   rat(R1,X2,Y2,T),rat(R2,X1,Y1,T),R1<R2.
:- time(T),sat(S1,X,Y,T),sat(S2,X,Y,T),S1<S2.
:- time(T),carrying(R,S1,T),rat(R,X,Y,T),sat(S2,X,Y,T),S1!=S2.
:- time(T),carrying(R,S1,T),carrying(R,S2,T),S1<S2.
:- time(T),carrying(R1,S,T),carrying(R2,S,T),R1<R2.
:- time(T),stock(_,_,Q,T),Q<0.
:- time(T),remaining(_,_,Q,T),Q<0.
:- remaining(_,_,Q,horizon),Q!=0.

#show occurs/3.

% Reject aggregate overdraw before it could remove the next quantity state.
:- step(T),stock(I,S,Q,T-1),
   Q < #sum { U,R,O : occurs(object(robot,R),deliver(O,I,U),T),carrying(R,S,T-1) }.
:- step(T),remaining(O,I,Q,T-1),
   Q < #sum { U,R : occurs(object(robot,R),deliver(O,I,U),T) }.
:- initial_stock(I,S,_),time(T),not 1 { stock(I,S,Q,T) : stock_range(I,S,Q) } 1.
:- demand(O,I,_),time(T),not 1 { remaining(O,I,Q,T) : remaining_range(O,I,Q) } 1.
