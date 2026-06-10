// messages.msg - Message definitions for VANET Sybil Attack Detection
// OMNeT++ 6.0.2 MSG6 format

cplusplus {{
#include <string>
}}

namespace vanet;

// Challenge message sent from FogNode -> RSU -> Vehicles
packet ChallengeMessage extends cPacket
{
    string fogId;
    simtime_t timestamp;
    int nonce;
    int delayParameter;
    bool isEncrypted = false;
}

// VDF response sent from Vehicle -> RSU -> FogNode
packet VDFResponseMessage extends cPacket
{
    string vehicleId;
    string fogId;
    string challengeHash;
    long response;
    double responseTime;
    double posX;
    double posY;
    double speed;
    simtime_t timestamp;
    bool isEncrypted = false;
}

// Classification result sent from FogNode -> RSU -> Vehicle
packet ClassificationMessage extends cPacket
{
    string vehicleId;
    double suspicionScore;
    string classification;
    bool isEncrypted = false;
}

// Vehicle beacon for registration with RSU
packet VehicleBeacon extends cPacket
{
    string vehicleId;
    string certId;
    double posX;
    double posY;
    double speed;
    simtime_t timestamp;
    bool isEncrypted = false;
}
