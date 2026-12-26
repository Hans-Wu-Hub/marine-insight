package local.marine.neo4j;

import org.neo4j.configuration.helpers.SocketAddress;
import org.neo4j.configuration.connectors.BoltConnector;
import org.neo4j.harness.Neo4j;
import org.neo4j.harness.Neo4jBuilders;

/** Starts a real Neo4j 5.26 kernel with a local Bolt endpoint for verification. */
public final class VerifyServer {
    private VerifyServer() {}

    public static void main(String[] args) throws Exception {
        Neo4j server = Neo4jBuilders.newInProcessBuilder()
                .withConfig(BoltConnector.enabled, true)
                .withConfig(BoltConnector.listen_address, new SocketAddress("127.0.0.1", 7687))
                .build();
        Runtime.getRuntime().addShutdownHook(new Thread(server::close));
        System.out.println("NEO4J_HARNESS_READY bolt://127.0.0.1:7687");
        System.out.flush();
        Thread.currentThread().join();
    }
}
