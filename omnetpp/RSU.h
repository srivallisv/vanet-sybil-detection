//
// RSU.h - Road-Side Unit Module for VANET Sybil Attack Detection
// Relays challenges from FogNode to vehicles and responses back
//

#ifndef RSU_H_
#define RSU_H_

#include <omnetpp.h>
#include "veins/base/utils/Coord.h"
#include "messages_m.h"
#include <vector>
#include <map>
#include <string>

using namespace omnetpp;

namespace vanet {

class RSU : public cSimpleModule {
public:
    virtual void initialize() override;
    virtual void handleMessage(cMessage* msg) override;
    virtual void finish() override;

private:
    // RSU parameters
    std::string rsuId;
    double posX, posY;
    double commRange;
    double broadcastInterval;
    std::string connectedFogId;

    // Registered vehicles: vehicleId -> position
    std::map<std::string, veins::Coord> registeredVehicles;

    // Timers
    cMessage* broadcastTimer;

    // Pending challenge to broadcast
    ChallengeMessage* pendingChallenge;

    // RSA abstraction
    void encryptAndSend(cPacket* pkt, cGate* gate);
    void decryptReceived(cPacket* pkt);

    // Broadcast challenge to all vehicles in range
    void broadcastChallenge(ChallengeMessage* challenge);

    // Forward VDF response to FogNode
    void forwardToFogNode(VDFResponseMessage* response);

    // Forward classification to vehicle
    void forwardToVehicle(ClassificationMessage* classification);

    // Statistics
    int challengesRelayed;
    int responsesForwarded;
    int vehiclesRegistered;
};

} // namespace vanet

#endif
