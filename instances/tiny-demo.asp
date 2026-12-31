% New hand-checkable example, distinct from the five course instances.
init(object(node,n1),value(at,pair(1,1))).
init(object(node,n2),value(at,pair(2,1))).
init(object(robot,robot_a),value(at,pair(1,1))).
init(object(shelf,shelf_a),value(at,pair(1,1))).
init(object(pickingStation,station_b),value(at,pair(2,1))).
init(object(product,part),value(on,pair(shelf_a,2))).
init(object(order,order_z),value(pickingStation,station_b)).
init(object(order,order_z),value(line,pair(part,2))).
