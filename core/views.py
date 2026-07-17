from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from . import services
from . import hos_engine
from . import log_drawer

class RouteLogView(APIView):
    def post(self, request):
        data = request.data
        current_loc = data.get('current_location')
        pickup_loc = data.get('pickup_location')
        dropoff_loc = data.get('dropoff_location')
        try:
            cycle_used = float(data.get('current_cycle_used', 0))
        except ValueError:
            cycle_used = 0.0

        if not all([current_loc, pickup_loc, dropoff_loc]):
            return Response({"error": "Missing locations"}, status=status.HTTP_400_BAD_REQUEST)

        # Geocode
        p1 = services.geocode(current_loc)
        p2 = services.geocode(pickup_loc)
        p3 = services.geocode(dropoff_loc)

        if not all([p1, p2, p3]):
            return Response({"error": "Could not geocode one or more locations"}, status=status.HTTP_400_BAD_REQUEST)

        # Route
        route = services.get_route([p1, p2, p3])
        if not route:
            return Response({"error": "Could not calculate route"}, status=status.HTTP_400_BAD_REQUEST)

        # Simulate HOS
        schedule = hos_engine.generate_schedule(route, cycle_used)

        # Generate Logs
        images = log_drawer.draw_schedule_on_log(schedule, None)

        return Response({
            "route": route['geometry'],
            "schedule": schedule,
            "images": images,
            "distance_meters": route['distance'],
            "duration_seconds": route['duration'],
            "waypoints": [p1, p2, p3]
        })
