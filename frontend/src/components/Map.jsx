import { useEffect } from 'react';
import { MapContainer, TileLayer, Polyline, Marker, Popup, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';

// Fix leaflet icon issue
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
    iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
    iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
});

function ChangeView({ center, bounds }) {
    const map = useMap();
    useEffect(() => {
        if (bounds && bounds.length > 0) {
            map.fitBounds(bounds);
        } else if (center) {
            map.setView(center, map.getZoom());
        }
    }, [center, bounds, map]);
    return null;
}

export default function Map({ routeGeometry, waypoints }) {
    // routeGeometry is GeoJSON geometry (LineString), coordinates are [lon, lat]
    // Leaflet expects [lat, lon]
    let positions = [];
    if (routeGeometry && routeGeometry.coordinates) {
        positions = routeGeometry.coordinates.map(coord => [coord[1], coord[0]]);
    }

    let bounds = null;
    if (positions.length > 0) {
        bounds = L.latLngBounds(positions);
    } else if (waypoints && waypoints.length > 0) {
        bounds = L.latLngBounds(waypoints);
    }

    const defaultCenter = [39.8283, -98.5795]; // Center of US

    return (
        <div style={{ height: '400px', width: '100%', borderRadius: '12px', overflow: 'hidden', boxShadow: '0 4px 6px rgba(0,0,0,0.3)' }}>
            <MapContainer center={defaultCenter} zoom={4} style={{ height: '100%', width: '100%' }}>
                <TileLayer
                    url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
                    attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
                />
                <ChangeView bounds={bounds} />
                {positions.length > 0 && <Polyline positions={positions} color="#3b82f6" weight={5} opacity={0.8} />}
                {waypoints && waypoints.map((wp, i) => (
                    <Marker key={i} position={wp}>
                        <Popup>{i === 0 ? 'Current' : i === 1 ? 'Pickup' : 'Dropoff'}</Popup>
                    </Marker>
                ))}
            </MapContainer>
        </div>
    );
}
