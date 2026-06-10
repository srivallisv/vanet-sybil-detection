//
// VehicleApp.h - Vehicle Application for VANET Sybil Attack Detection
// Extends veins::DemoBaseApplLayer for IEEE 802.11p communication
//

#ifndef VEHICLEAPP_H_
#define VEHICLEAPP_H_

#include "veins/modules/application/ieee80211p/DemoBaseApplLayer.h"
#include "veins/modules/mobility/traci/TraCIMobility.h"
#include "messages_m.h"
#include <string>
#include <sstream>

namespace vanet {

class VehicleApp : public veins::DemoBaseApplLayer {
public:
    void initialize(int stage) override;
    void finish() override;

protected:
    void handleSelfMsg(cMessage* msg) override;
    void onWSM(veins::BaseFrame1609_4* frame) override;
    void onWSA(veins::DemoServiceAdvertisment* wsa) override;
    void handlePositionUpdate(cObject* obj) override;

private:
    // Vehicle attributes
    std::string vehicleId;
    std::string certId;
    std::string rsuId;
    veins::TraCIMobility* mobility;
    veins::Coord lastPosition;
    simtime_t lastPositionTime;
    double commRange;

    // VDF related
    bool puzzleReceived;
    std::string currentFogId;
    int currentNonce;
    int delayParameter;
    simtime_t challengeTimestamp;

    // RSA simulation (abstraction layer)
    void encryptAndSend(cPacket* pkt, const char* gateName);
    void decryptReceived(cPacket* pkt);

    // VDF computation
    std::string computeSHA256(const std::string& input);
    long computeVDF(const std::string& challengeHash, int t, int N);

    // Send direct to RSU module
    void sendToRSU(cPacket* pkt);

    // Timers
    cMessage* beaconTimer;
    cMessage* vdfSolveTimer;

    // Statistics
    int puzzlesSolved;
    int messagesReceived;
};

} // namespace vanet

#endif
