//
// RSU.cc - Road-Side Unit Implementation
// VANET Sybil Attack Detection
// Relays challenges and responses between FogNode and vehicles
//

#include "RSU.h"
#include "veins/base/utils/Coord.h"

using namespace omnetpp;

namespace vanet {

Define_Module(RSU);

void RSU::initialize()
{
    // Read NED parameters
    rsuId = par("rsuId").stringValue();
    posX = par("posX").doubleValue();
    posY = par("posY").doubleValue();
    commRange = par("commRange").doubleValue();
    broadcastInterval = par("broadcastInterval").doubleValue();
    connectedFogId = par("connectedFogId").stringValue();

    // Initialize state
    pendingChallenge = nullptr;
    challengesRelayed = 0;
    responsesForwarded = 0;
    vehiclesRegistered = 0;

    // Initialize broadcast timer (but don't schedule yet - wait for challenge)
    broadcastTimer = new cMessage("broadcastTimer");

    EV_INFO << "[RSU] Initialized RSU: " << rsuId
            << " at position (" << posX << ", " << posY << ")"
            << " range: " << commRange
            << " connected to FogNode: " << connectedFogId << std::endl;
}

void RSU::handleMessage(cMessage* msg)
{
    if (msg->isSelfMessage()) {
        // Broadcast timer fired
        if (msg == broadcastTimer) {
            if (pendingChallenge) {
                EV_INFO << "[RSU] " << rsuId
                        << " broadcasting challenge to all vehicles" << std::endl;
                broadcastChallenge(pendingChallenge);
                // Don't delete pendingChallenge - keep for reference
            }
        }
        return;
    }

    // Handle messages from FogNode (via gate)
    if (msg->arrivedOn("fogIn")) {
        // Message from FogNode
        ChallengeMessage* challenge = dynamic_cast<ChallengeMessage*>(msg);
        if (challenge) {
            // Decrypt the challenge from FogNode
            decryptReceived(challenge);

            EV_INFO << "[RSU] " << rsuId
                    << " received challenge from FogNode: " << challenge->getFogId()
                    << " Nonce: " << challenge->getNonce()
                    << " t: " << challenge->getDelayParameter() << std::endl;

            // Store as pending challenge
            if (pendingChallenge) {
                delete pendingChallenge;
            }
            pendingChallenge = challenge->dup();

            // Broadcast immediately to vehicles
            broadcastChallenge(challenge);
            challengesRelayed++;
            return;
        }

        ClassificationMessage* classification = dynamic_cast<ClassificationMessage*>(msg);
        if (classification) {
            decryptReceived(classification);

            EV_INFO << "[RSU] " << rsuId
                    << " received classification for vehicle: " << classification->getVehicleId()
                    << " Result: " << classification->getClassification()
                    << " Score: " << classification->getSuspicionScore() << std::endl;

            // Forward classification to the specific vehicle
            forwardToVehicle(classification->dup());
            delete msg;
            return;
        }

        delete msg;
        return;
    }

    // Handle direct messages from vehicles (arrived via sendDirect on fogIn gate)
    // Since vehicles use sendDirect to this module's fogIn gate,
    // we need to handle vehicle messages here too

    VDFResponseMessage* vdfResponse = dynamic_cast<VDFResponseMessage*>(msg);
    if (vdfResponse) {
        decryptReceived(vdfResponse);

        EV_INFO << "[RSU] " << rsuId
                << " received VDF response from vehicle: " << vdfResponse->getVehicleId()
                << " Response: " << vdfResponse->getResponse()
                << " Pos=(" << vdfResponse->getPosX() << "," << vdfResponse->getPosY() << ")"
                << std::endl;

        // Re-encrypt and forward to FogNode
        forwardToFogNode(vdfResponse->dup());
        responsesForwarded++;
        delete msg;
        return;
    }

    VehicleBeacon* beacon = dynamic_cast<VehicleBeacon*>(msg);
    if (beacon) {
        decryptReceived(beacon);

        std::string vehId = beacon->getVehicleId();
        veins::Coord vehPos(beacon->getPosX(), beacon->getPosY(), 0);

        // Check if vehicle is within communication range
        veins::Coord rsuPos(posX, posY, 0);
        double distance = rsuPos.distance(vehPos);

        if (distance <= commRange) {
            registeredVehicles[vehId] = vehPos;
            vehiclesRegistered++;

            EV_INFO << "[RSU] " << rsuId
                    << " registered vehicle: " << vehId
                    << " at distance: " << distance
                    << " Pos=(" << beacon->getPosX() << "," << beacon->getPosY() << ")"
                    << std::endl;

            // Forward beacon to FogNode for initial position tracking
            VehicleBeacon* fwdBeacon = beacon->dup();
            fwdBeacon->setIsEncrypted(true);
            send(fwdBeacon, "fogOut");
        } else {
            EV_INFO << "[RSU] " << rsuId
                    << " vehicle " << vehId
                    << " out of range (distance: " << distance << ")" << std::endl;
        }

        delete msg;
        return;
    }

    // Unknown message type
    EV_WARN << "[RSU] " << rsuId << " received unknown message: " << msg->getName() << std::endl;
    delete msg;
}

void RSU::broadcastChallenge(ChallengeMessage* challenge)
{
    // Iterate over all vehicle (Car) modules in the network
    cModule* network = getParentModule();

    int vehicleCount = 0;

    for (cModule::SubmoduleIterator it(network); !it.end(); ++it) {
        cModule* mod = *it;

        // Check if this module is a vehicle node (has "appl" submodule)
        if (mod->hasSubmodule("appl")) {
            cModule* appl = mod->getSubmodule("appl");
            if (appl) {
                // Check distance to vehicle
                // We need to check if the vehicle has a mobility submodule
                cModule* mobilityMod = mod->getSubmodule("veinsmobility");

                // Create a duplicate challenge for each vehicle
                ChallengeMessage* dupChallenge = challenge->dup();
                dupChallenge->setIsEncrypted(true);

                // Wrap in a BaseFrame1609_4 for onWSM handling
                veins::BaseFrame1609_4* frame = new veins::BaseFrame1609_4("ChallengeFrame");
                frame->encapsulate(dupChallenge);

                // Send directly to vehicle's application layer
                // In Veins, DemoBaseApplLayer listens on the lowerLayerIn gate
                // But for sendDirect, we target the module directly
                sendDirect(frame, appl, "lowerLayerIn");

                vehicleCount++;
            }
        }
    }

    EV_INFO << "[RSU] " << rsuId
            << " broadcasted challenge to " << vehicleCount << " vehicles" << std::endl;
}

void RSU::forwardToFogNode(VDFResponseMessage* response)
{
    // Encrypt and forward to FogNode via gate
    response->setIsEncrypted(true);

    EV_INFO << "[RSU] " << rsuId
            << " forwarding VDF response from " << response->getVehicleId()
            << " to FogNode" << std::endl;

    send(response, "fogOut");
}

void RSU::forwardToVehicle(ClassificationMessage* classification)
{
    // Find the vehicle module and send classification
    std::string targetVehicleId = classification->getVehicleId();
    cModule* network = getParentModule();

    for (cModule::SubmoduleIterator it(network); !it.end(); ++it) {
        cModule* mod = *it;

        if (mod->hasSubmodule("appl")) {
            cModule* appl = mod->getSubmodule("appl");
            if (appl) {
                // Check if this is the target vehicle
                // We need to look at the module's index and match
                cModule* mobilityMod = mod->getSubmodule("veinsmobility");
                if (mobilityMod) {
                    // Wrap in BaseFrame1609_4
                    ClassificationMessage* dupClass = classification->dup();
                    dupClass->setIsEncrypted(true);

                    veins::BaseFrame1609_4* frame = new veins::BaseFrame1609_4("ClassificationFrame");
                    frame->encapsulate(dupClass);

                    sendDirect(frame, appl, "lowerLayerIn");

                    EV_INFO << "[RSU] " << rsuId
                            << " forwarded classification to vehicle via broadcast"
                            << std::endl;
                }
            }
        }
    }

    delete classification;
}

// ========== RSA Abstraction ==========

void RSU::encryptAndSend(cPacket* pkt, cGate* gate)
{
    // RSA abstraction: mark as encrypted and send
    EV_INFO << "[RSU] " << rsuId
            << " encrypting packet: " << pkt->getName() << std::endl;

    ChallengeMessage* challenge = dynamic_cast<ChallengeMessage*>(pkt);
    if (challenge) challenge->setIsEncrypted(true);

    VDFResponseMessage* response = dynamic_cast<VDFResponseMessage*>(pkt);
    if (response) response->setIsEncrypted(true);

    ClassificationMessage* classification = dynamic_cast<ClassificationMessage*>(pkt);
    if (classification) classification->setIsEncrypted(true);

    send(pkt, gate);
}

void RSU::decryptReceived(cPacket* pkt)
{
    // RSA abstraction: mark as decrypted
    EV_INFO << "[RSU] " << rsuId
            << " decrypting packet: " << pkt->getName() << std::endl;

    ChallengeMessage* challenge = dynamic_cast<ChallengeMessage*>(pkt);
    if (challenge) challenge->setIsEncrypted(false);

    VDFResponseMessage* response = dynamic_cast<VDFResponseMessage*>(pkt);
    if (response) response->setIsEncrypted(false);

    ClassificationMessage* classification = dynamic_cast<ClassificationMessage*>(pkt);
    if (classification) classification->setIsEncrypted(false);

    VehicleBeacon* beacon = dynamic_cast<VehicleBeacon*>(pkt);
    if (beacon) beacon->setIsEncrypted(false);
}

void RSU::finish()
{
    // Record statistics
    recordScalar("challengesRelayed", challengesRelayed);
    recordScalar("responsesForwarded", responsesForwarded);
    recordScalar("vehiclesRegistered", vehiclesRegistered);

    // Clean up
    if (pendingChallenge) {
        delete pendingChallenge;
        pendingChallenge = nullptr;
    }

    cancelAndDelete(broadcastTimer);

    EV_INFO << "[RSU] " << rsuId << " finished. "
            << "Challenges relayed: " << challengesRelayed
            << " Responses forwarded: " << responsesForwarded
            << " Vehicles registered: " << vehiclesRegistered << std::endl;
}

} // namespace vanet
