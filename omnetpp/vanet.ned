// vanet.ned - Network definition for VANET Sybil Attack Detection
// Using Veins 5.3.1 and OMNeT++ 6.0.2
package vanet;

import org.car2x.veins.base.connectionManager.ConnectionManager;
import org.car2x.veins.base.modules.BaseWorldUtility;
import org.car2x.veins.modules.mobility.traci.TraCIScenarioManagerLaunchd;

// RSU Module - Infrastructure node for relaying challenges and responses
simple RSUModule
{
    parameters:
        string rsuId = default("RSU1");
        double posX = default(500);
        double posY = default(500);
        double commRange @unit(m) = default(500m);
        double broadcastInterval @unit(s) = default(10s);
        string connectedFogId = default("F1");
        @display("i=block/wrxtx;is=l");

    gates:
        input fogIn;        // Input from FogNode
        output fogOut;      // Output to FogNode
}

// FogNode Module - Computes VDF scores and classifies vehicles
simple FogNodeModule
{
    parameters:
        string fogId = default("F1");
        double challengeInterval @unit(s) = default(10s);
        int delayParameter = default(5);
        int modN = default(1009);
        double threshold @mutable = default(0);
        @display("i=misc/cloud;is=l");

    gates:
        input rsuIn;        // Input from RSU
        output rsuOut;      // Output to RSU
}

// Main VANET Network
network VANETNetwork
{
    parameters:
        double playgroundSizeX @unit(m);
        double playgroundSizeY @unit(m);
        double playgroundSizeZ @unit(m) = default(50m);
        int numVehicles = default(10);      // Reference count for documentation
        @display("bgb=$playgroundSizeX,$playgroundSizeY");

    submodules:
        connectionManager: ConnectionManager {
            parameters:
                @display("p=50,50;i=abstract/multicast");
        }

        world: BaseWorldUtility {
            parameters:
                playgroundSizeX = parent.playgroundSizeX;
                playgroundSizeY = parent.playgroundSizeY;
                playgroundSizeZ = parent.playgroundSizeZ;
                @display("p=50,150;i=misc/globe");
        }

        manager: TraCIScenarioManagerLaunchd {
            parameters:
                @display("p=50,250;i=block/network2");
        }

        rsu: RSUModule {
            parameters:
                @display("p=500,500;i=block/wrxtx;is=l");
        }

        fogNode: FogNodeModule {
            parameters:
                @display("p=500,600;i=misc/cloud;is=l");
        }

    connections:
        rsu.fogOut --> fogNode.rsuIn;
        fogNode.rsuOut --> rsu.fogIn;
}
